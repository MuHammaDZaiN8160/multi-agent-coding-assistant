import json

from core.llm import call_llm
from core.logger import logger
from utils.json_parser import extract_json, extract_code

_SYSTEM = (
    "You are an expert debugger and integration specialist. You find cross-file "
    "integration bugs, missing dependencies, and runtime errors. Be precise."
)


def debugger_agent(state: dict) -> dict:
    logger.info("🐛 Debugger → checking project-wide integration")

    final_code = state.get("final_code") or state.get("code", {})
    plan = state["plan"]

    snapshot = _build_snapshot(final_code)
    issues = _find_issues(snapshot, plan)

    if not issues:
        logger.info("✅ Debugger: no integration issues found")
        return {
            "final_code": final_code,
            "debug_report": "No issues found.",
            "current_step": "done",
        }

    logger.info(f"   Found issues in {len(issues)} file(s) — applying fixes")
    patched = dict(final_code)

    for file_path, issue_desc in issues.items():
        if file_path in patched:
            logger.info(f"   🔧 Fixing: {file_path}")
            patched[file_path] = _fix_file(
                file_path, patched[file_path], issue_desc, patched
            )

    logger.info("✅ Debugger: all fixes applied")
    return {
        "final_code": patched,
        "debug_report": json.dumps(issues, indent=2),
        "current_step": "done",
    }


# ── helpers ───────────────────────────────────────────────────────────────────

def _build_snapshot(code: dict) -> str:
    parts = []
    for path, content in code.items():
        # Keep preview short to stay under TPM limits
        preview = content[:400] + "\n# ... truncated" if len(content) > 400 else content
        parts.append(f"=== {path} ===\n{preview}")
    return "\n\n".join(parts)


def _find_issues(snapshot: str, plan: dict) -> dict:
    prompt = f"""Analyze this multi-file {plan.get('project_type', 'project')} for integration bugs.

{snapshot}

Look for:
- Imports referencing modules/files that do not exist in the project
- Function calls with wrong argument counts or names
- Inconsistent variable/function names across files
- Missing configuration or entry-point setup
- Logic that would raise an immediate runtime error

Return a JSON object mapping file paths to a short description of the issue.
For files with NO issues, omit them entirely.
If the whole project looks correct, return an empty object {{}}.

Return ONLY valid JSON — no prose."""

    # Small token budget — response is just a JSON object
    raw = call_llm(prompt, system=_SYSTEM, temperature=0.1, max_tokens=512)
    issues = extract_json(raw)
    return issues if isinstance(issues, dict) else {}


def _fix_file(path: str, content: str, issue: str, all_code: dict) -> str:
    other = "\n".join(f"  - {p}" for p in all_code if p != path)

    prompt = f"""Fix the identified issue in this file.

File: {path}
Issue: {issue}

Other project files:
{other}

--- Current code ---
{content}
--- End ---

Return ONLY the fixed, complete code for {path}."""

    raw = call_llm(prompt, system=_SYSTEM, temperature=0.1)
    return extract_code(raw, path)
