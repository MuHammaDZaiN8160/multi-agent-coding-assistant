import json

from core.llm import call_llm
from core.logger import logger
from utils.json_parser import extract_json

_SYSTEM = (
    "You are a software architect. Design minimal, clean file structures for "
    "software projects. Respond with valid JSON only."
)

_PROMPT_TEMPLATE = """Design the file structure for this project.

Project Plan:
{plan}

Return ONLY this JSON (no extra text):
{{
  "files": [
    {{
      "path": "relative/path/to/file.ext",
      "description": "what this file contains",
      "type": "entrypoint | config | module | template | test | util | docs"
    }}
  ]
}}

Rules:
- Always include README.md
- Always include requirements.txt (Python) or package.json (JS/TS)
- Python projects: include __init__.py inside any sub-packages
- Max 12 files for simple, 18 for medium/complex
- No empty placeholder files
- Use flat structure unless nesting is clearly necessary"""


def architect_agent(state: dict) -> dict:
    logger.info("🏗  Architect → designing file structure")

    raw = call_llm(
        _PROMPT_TEMPLATE.format(plan=json.dumps(state["plan"], indent=2)),
        system=_SYSTEM,
    )
    architecture = extract_json(raw)

    if architecture is None or "files" not in architecture:
        logger.warning("Architect: JSON parse failed — using minimal fallback structure")
        architecture = {
            "files": [
                {"path": "main.py", "description": "Entry point", "type": "entrypoint"},
                {"path": "README.md", "description": "Documentation", "type": "docs"},
                {"path": "requirements.txt", "description": "Dependencies", "type": "config"},
            ]
        }

    count = len(architecture["files"])
    logger.info(f"✅ Architecture ready: {count} files planned")
    for f in architecture["files"]:
        path = f["path"] if isinstance(f, dict) else f
        logger.debug(f"   - {path}")

    return {"architecture": architecture, "current_step": "coder"}
