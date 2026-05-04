from core.llm import call_llm
from core.logger import logger
from utils.json_parser import extract_json

_SYSTEM = (
    "You are a senior software architect. Analyze project requests and output "
    "precise, structured JSON plans. Respond with valid JSON only — no prose."
)

_PROMPT_TEMPLATE = """Analyze this project request and return a JSON plan.

Request: {input}

Return ONLY this JSON structure (no extra text):
{{
  "project_name": "snake_case_name",
  "project_type": "web_app | api | cli | library | full_stack",
  "description": "one-sentence description",
  "features": ["feature1", "feature2"],
  "tech_stack": {{
    "language": "python | javascript | typescript",
    "framework": "framework name or null",
    "database": "database name or null",
    "frontend": "frontend lib or null",
    "extra_libs": ["lib1", "lib2"]
  }},
  "complexity": "simple | medium | complex"
}}

Be specific. Only include what the request actually needs."""


def planner_agent(state: dict) -> dict:
    logger.info("🗺  Planner → analyzing request")

    raw = call_llm(_PROMPT_TEMPLATE.format(input=state["input"]), system=_SYSTEM)
    plan = extract_json(raw)

    if plan is None:
        logger.warning("Planner: JSON parse failed — using minimal fallback plan")
        plan = {
            "project_name": "generated_project",
            "project_type": "app",
            "description": state["input"],
            "features": [],
            "tech_stack": {"language": "python", "extra_libs": []},
            "complexity": "simple",
        }

    project_name = plan.get("project_name", "project")
    logger.info(
        f"✅ Plan ready: {project_name} "
        f"[{plan.get('project_type', '?')} | {plan.get('complexity', '?')}]"
    )
    return {"plan": plan, "project_name": project_name, "current_step": "architect"}
