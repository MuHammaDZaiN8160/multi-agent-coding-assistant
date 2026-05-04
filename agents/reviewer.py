from core.llm import call_llm
from core.logger import logger
from utils.json_parser import extract_json, extract_code

_SYSTEM_IDENTIFY = (
    "You are a senior code reviewer. Identify bugs and issues across all project files. "
    "Be precise. Return valid JSON only."
)

_SYSTEM_FIX = (
    "You are a senior code reviewer. Fix the identified issue in this file. "
    "Return only the corrected, complete code — no commentary."
)


def reviewer_agent(state: dict) -> dict:
    logger.info("🔍 Reviewer → batch-reviewing generated code")

    code: dict = state["code"]
    plan: dict = state["plan"]

    # Docs pass through unchanged; only review real code files
    code_files = {
        p: c for p, c in code.items()
        if not (p.endswith((".md", ".txt")) and p != "package.json")
    }
    doc_files = {
        p: c for p, c in code.items()
        if p.endswith((".md", ".txt")) and p != "package.json"
    }

    # ── one LLM call to find all issues ──────────────────────────────────────
    issues = _identify_issues(code_files, plan)
    logger.info(f"   Issues found in {len(issues)}/{len(code_files)} file(s)")

    # ── fix only files that need it ───────────────────────────────────────────
    reviewed: dict[str, str] = dict(doc_files)
    for path, content in code_files.items():
        if path in issues:
            logger.info(f"   🔧 Fixing: {path} — {issues[path]}")
            reviewed[path] = _fix_file(path, content, issues[path], code_files)
        else:
            reviewed[path] = content

    logger.info(f"✅ Review done — fixed {len(issues)} file(s)")
    return {"final_code": reviewed, "current_step": "debugger"}


# ── helpers ───────────────────────────────────────────────────────────────────

def _identify_issues(code_files: dict, plan: dict) -> dict:
    """Single LLM call to triage ALL code files at once."""
    sections = "\n\n".join(
        f"=== {path} ===\n"
        + (content[:600] + "\n# ...(truncated)" if len(content) > 600 else content)
        for path, content in code_files.items()
    )

    prompt = f"""Review these code files from a {plan.get('project_type', 'project')}.

{sections}

Identify files that have any of:
- Missing or wrong imports
- Syntax errors
- Incorrect function signatures
- Obvious logic bugs
- Integration mismatches with other files in this project

Return a JSON object: {{ "file/path.ext": "short issue description", ... }}
Include ONLY files that have real problems.
If everything looks correct return an empty object {{}}.
Return ONLY valid JSON — no prose."""

    raw = call_llm(prompt, system=_SYSTEM_IDENTIFY, temperature=0.1, max_tokens=1024)
    result = extract_json(raw)
    return result if isinstance(result, dict) else {}


def _fix_file(path: str, content: str, issue: str, all_code: dict) -> str:
    other = ", ".join(p for p in all_code if p != path)

    prompt = f"""Fix the identified issue in this file.

File: {path}
Issue: {issue}
Other project files: {other}

--- Code ---
{content}
--- End ---

Return ONLY the corrected, complete code for {path}.
If no change is needed, return the original code unchanged."""

    raw = call_llm(prompt, system=_SYSTEM_FIX, temperature=0.1)
    return extract_code(raw, path)
