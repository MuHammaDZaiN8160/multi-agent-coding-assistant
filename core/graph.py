from langgraph.graph import StateGraph, END

from agents.planner import planner_agent
from agents.architect import architect_agent
from agents.coder import coder_agent
from agents.reviewer import reviewer_agent
from agents.debugger import debugger_agent
from core.state import AgentState


def build_graph():
    graph = StateGraph(AgentState)

    graph.add_node("planner", planner_agent)
    graph.add_node("architect", architect_agent)
    graph.add_node("coder", coder_agent)
    graph.add_node("reviewer", reviewer_agent)
    graph.add_node("debugger", debugger_agent)

    graph.set_entry_point("planner")

    graph.add_edge("planner", "architect")
    graph.add_edge("architect", "coder")
    graph.add_edge("coder", "reviewer")
    graph.add_edge("reviewer", "debugger")
    graph.add_edge("debugger", END)

    return graph.compile()
