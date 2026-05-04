import json

from core.llm import call_llm
from core.logger import logger
from utils.json_parser import extract_code
from utils.code_validator import check_python_syntax, is_python_file

_SYSTEM = (
    "You are an expert software engineer. Write clean, production-quality, complete "
    "code. No TODOs, no placeholders. Return only the code — no explanation."
)


# ── public agent ──────────────────────────────────────────────────────────────

def coder_agent(state: dict) -> dict:
    logger.info("💻 Coder → generating code for all files")

    plan = state["plan"]
    files = state["architecture"]["files"]
    generated: dict[str, str] = {}
    manifest = _build_manifest(files)

    for file_info in files:
        path = file_info["path"] if isinstance(file_info, dict) else file_info
        description = (
            file_info.get("description", "") if isinstance(file_info, dict) else ""
        )

        logger.info(f"   📄 Generating: {path}")

        try:
            if path.endswith("README.md"):
                content = _gen_readme(plan, files)
            elif path.endswith("requirements.txt"):
                content = _gen_requirements(plan)
            elif path == "package.json":
                content = _gen_package_json(plan)
            else:
                content = _gen_code(path, description, plan, manifest, generated)

            # Validate Python syntax and auto-fix on failure
            if is_python_file(path):
                valid, error = check_python_syntax(content)
                if not valid:
                    logger.warning(f"   ⚠️  Syntax error in {path}: {error} — auto-fixing")
                    content = _fix_syntax(path, content, error)

        except Exception as exc:
            logger.error(f"   ❌ Failed to generate {path}: {exc}")
            content = f"# Error: could not generate {path}\n# {exc}\n"

        generated[path] = content

    logger.info(f"✅ Coder done: {len(generated)} files generated")
    return {"code": generated, "current_step": "reviewer"}


# ── helpers ───────────────────────────────────────────────────────────────────

def _build_manifest(files: list) -> str:
    lines = ["Project files:"]
    for f in files:
        path = f["path"] if isinstance(f, dict) else f
        desc = f.get("description", "") if isinstance(f, dict) else ""
        lines.append(f"  - {path}: {desc}")
    return "\n".join(lines)


def _gen_code(
    path: str,
    description: str,
    plan: dict,
    manifest: str,
    already_generated: dict,
) -> str:
    # Include a concise preview of recently generated code files for consistency
    ctx_parts = [
        f"### {p}\n```\n{c[:600]}{'...(truncated)' if len(c) > 600 else ''}\n```"
        for p, c in already_generated.items()
        if not p.endswith((".md", ".txt"))
    ]
    context = "\n\n".join(ctx_parts[-3:])  # last 3 non-doc files
    context_section = f"Previously generated files (maintain consistency):\n{context}" if context else ""

    prompt = f"""Generate complete, production-quality code for this file.

File: {path}
Purpose: {description}

Project:
- Name: {plan.get('project_name', 'project')}
- Type: {plan.get('project_type', 'app')}
- Features: {', '.join(plan.get('features', []))}
- Stack: {json.dumps(plan.get('tech_stack', {}), indent=2)}

{manifest}

{context_section}

Requirements:
- Complete working code — no TODOs, no placeholders
- All necessary imports included
- Proper error handling where appropriate
- Follow best practices for the language / framework

Return ONLY the code for {path}."""

    raw = call_llm(prompt, system=_SYSTEM, temperature=0.2)
    return extract_code(raw, path)


def _fix_syntax(path: str, content: str, error: str) -> str:
    prompt = f"""This Python file has a syntax error. Fix it.

File: {path}
Syntax error: {error}

--- Code ---
{content}
--- End ---

Return ONLY the corrected Python code."""
    raw = call_llm(prompt, system=_SYSTEM, temperature=0.1)
    return extract_code(raw, path)


def _gen_readme(plan: dict, files: list) -> str:
    tech = plan.get("tech_stack", {})
    tech_lines = "\n".join(
        f"- **{k.replace('_', ' ').title()}**: {v}"
        for k, v in tech.items()
        if v and v != "null"
    )
    file_lines = "\n".join(
        f"- `{(f['path'] if isinstance(f, dict) else f)}` — "
        f"{(f.get('description', '') if isinstance(f, dict) else '')}"
        for f in files
    )
    feat_lines = "\n".join(f"- {feat}" for feat in plan.get("features", []))

    return f"""# {plan.get('project_name', 'Project').replace('_', ' ').title()}

{plan.get('description', '')}

## Features

{feat_lines}

## Tech Stack

{tech_lines}

## Project Structure

{file_lines}

## Setup

```bash
pip install -r requirements.txt
python main.py
```

## Usage

Run the project using the setup command above and follow any on-screen prompts.
"""


def _gen_requirements(plan: dict) -> str:
    tech = plan.get("tech_stack", {})
    framework = (tech.get("framework") or "").lower()
    database = (tech.get("database") or "").lower()
    extra = [x.lower() for x in (tech.get("extra_libs") or tech.get("additional") or [])]

    libs: set[str] = {"python-dotenv>=1.0.0"}

    if "flask" in framework:
        libs.update(["flask>=3.0.0", "flask-cors>=4.0.0"])
    if "fastapi" in framework:
        libs.update(["fastapi>=0.111.0", "uvicorn[standard]>=0.30.0"])
    if "django" in framework:
        libs.add("django>=5.0.0")
    if "streamlit" in framework or any("streamlit" in e for e in extra):
        libs.add("streamlit>=1.35.0")
    if "sqlalchemy" in extra or "sqlite" in database:
        libs.add("sqlalchemy>=2.0.0")
    if "postgres" in database or "postgresql" in database:
        libs.update(["sqlalchemy>=2.0.0", "psycopg2-binary>=2.9.0"])
    if "redis" in database:
        libs.add("redis>=5.0.0")
    if any("openai" in e for e in extra):
        libs.add("openai>=1.30.0")
    if any(e in extra for e in ("requests", "httpx")):
        libs.add("requests>=2.31.0")
    if any("pydantic" in e for e in extra):
        libs.add("pydantic>=2.7.0")
    if any("pytest" in e for e in extra):
        libs.add("pytest>=8.2.0")
    if any("celery" in e for e in extra):
        libs.add("celery>=5.3.0")

    return "\n".join(sorted(libs)) + "\n"


def _gen_package_json(plan: dict) -> str:
    name = plan.get("project_name", "project").replace("_", "-")
    tech = plan.get("tech_stack", {})
    framework = (tech.get("framework") or "").lower()
    frontend = (tech.get("frontend") or "").lower()
    language = (tech.get("language") or "").lower()

    deps: dict[str, str] = {}
    dev_deps: dict[str, str] = {}

    if "typescript" in language:
        dev_deps.update({"typescript": "^5.4.0", "ts-node": "^10.9.0", "@types/node": "^20.0.0"})

    if "react" in frontend:
        deps.update({"react": "^18.3.0", "react-dom": "^18.3.0"})
        if "typescript" in language:
            dev_deps.update({"@types/react": "^18.3.0", "@types/react-dom": "^18.3.0"})
    if "next" in framework:
        deps["next"] = "^14.2.0"
    if "express" in framework:
        deps["express"] = "^4.19.0"
        if "typescript" in language:
            dev_deps["@types/express"] = "^4.17.0"
    if "vue" in frontend:
        deps["vue"] = "^3.4.0"

    scripts = {"start": "node index.js", "dev": "node --watch index.js"}
    if "typescript" in language:
        scripts = {"start": "ts-node src/index.ts", "build": "tsc", "dev": "ts-node src/index.ts"}
    if "next" in framework:
        scripts = {"dev": "next dev", "build": "next build", "start": "next start"}

    return (
        json.dumps(
            {
                "name": name,
                "version": "1.0.0",
                "description": plan.get("description", ""),
                "main": "index.js",
                "scripts": scripts,
                "dependencies": deps,
                "devDependencies": dev_deps,
            },
            indent=2,
        )
        + "\n"
    )
