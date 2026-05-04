import sys

from core.graph import build_graph
from utils.file_writer import save_files

_STEP_LABELS = {
    "planner":   "🗺  Planner   → Analyzing request",
    "architect": "🏗  Architect → Designing file structure",
    "coder":     "💻 Coder     → Generating code files",
    "reviewer":  "🔍 Reviewer  → Reviewing and fixing code",
    "debugger":  "🐛 Debugger  → Checking integration issues",
}


def run(prompt: str, output_dir: str = "output") -> dict:
    print(f"\n🚀 Multi-Agent Coding Assistant")
    print(f"📝 Prompt: {prompt}")
    print("─" * 60)

    graph = build_graph()
    result: dict = {}

    for event in graph.stream({"input": prompt}):
        node_name = next(iter(event))
        result.update(event[node_name])

        if node_name in _STEP_LABELS:
            print(f"  ✅ {_STEP_LABELS[node_name]}")

    print("─" * 60)

    files = result.get("final_code") or result.get("code", {})
    created = save_files(files, folder=output_dir)

    print(f"\n✅ Project generated in ./{output_dir}/")
    print(f"📁 Files written ({len(created)}):")
    for path in created:
        print(f"   {path}")

    debug = result.get("debug_report", "")
    if debug and debug != "No issues found.":
        print(f"\n🐛 Debug report:\n{debug}")

    return result


if __name__ == "__main__":
    if len(sys.argv) > 1:
        user_input = " ".join(sys.argv[1:])
    else:
        user_input = input("\nEnter your project idea: ").strip()

    if not user_input:
        print("Error: please provide a project description.")
        sys.exit(1)

    run(user_input)
