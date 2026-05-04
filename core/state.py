from typing import TypedDict, Dict, List, Any


class AgentState(TypedDict, total=False):
    input: str
    plan: Dict[str, Any]
    architecture: Dict[str, Any]
    code: Dict[str, str]
    final_code: Dict[str, str]
    debug_report: str
    errors: List[str]
    current_step: str
    project_name: str
