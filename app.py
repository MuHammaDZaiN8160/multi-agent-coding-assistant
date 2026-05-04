import io
import json
import zipfile

import streamlit as st

from core.graph import build_graph
from utils.file_writer import save_files

# ── page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Multi-Agent Coding Assistant",
    page_icon="🤖",
    layout="wide",
)

# ── sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.header("⚙️ Settings")
    output_folder = st.text_input("Output folder", value="output")
    st.divider()
    st.markdown("### Pipeline")
    st.markdown(
        """
| Step | Agent | Role |
|------|-------|------|
| 1 | 🗺 Planner | Analyzes request → JSON plan |
| 2 | 🏗 Architect | Designs file structure |
| 3 | 💻 Coder | Generates code for every file |
| 4 | 🔍 Reviewer | Reviews and fixes each file |
| 5 | 🐛 Debugger | Checks cross-file integration |
"""
    )

# ── main UI ───────────────────────────────────────────────────────────────────
st.title("🤖 Multi-Agent Coding Assistant")
st.caption("Converts natural language prompts into fully functional, multi-file projects.")

prompt = st.text_area(
    "Describe the project you want to build:",
    placeholder="e.g. Build a REST API for a todo app using FastAPI and SQLite",
    height=110,
)

col_gen, col_clear, _ = st.columns([1, 1, 6])
generate = col_gen.button("🚀 Generate", type="primary", use_container_width=True)
clear = col_clear.button("🗑 Clear", use_container_width=True)

if clear:
    st.rerun()

# ── pipeline execution ────────────────────────────────────────────────────────
_STEPS = {
    "planner":   ("🗺  Planner",   "Analyzing your request"),
    "architect": ("🏗  Architect",  "Designing file structure"),
    "coder":     ("💻 Coder",      "Generating code files"),
    "reviewer":  ("🔍 Reviewer",   "Reviewing and fixing code"),
    "debugger":  ("🐛 Debugger",   "Checking for integration issues"),
}

if generate and prompt.strip():
    graph = build_graph()
    accumulated: dict = {}

    with st.status("Running agents…", expanded=True) as status:
        for event in graph.stream({"input": prompt.strip()}):
            node_name = next(iter(event))
            node_state = event[node_name]
            accumulated.update(node_state)

            if node_name in _STEPS:
                icon, desc = _STEPS[node_name]
                st.write(f"{icon} — {desc} ✅")

        status.update(label="✅ Project generated!", state="complete", expanded=False)

    final_code: dict = accumulated.get("final_code") or accumulated.get("code", {})
    save_files(final_code, folder=output_folder)

    # ── results tabs ──────────────────────────────────────────────────────────
    st.divider()
    tab_plan, tab_arch, tab_files, tab_debug = st.tabs(
        ["📋 Plan", "🏗 Architecture", "📁 Files", "🐛 Debug Report"]
    )

    with tab_plan:
        st.json(accumulated.get("plan", {}))

    with tab_arch:
        arch_files = accumulated.get("architecture", {}).get("files", [])
        for f in arch_files:
            path = f["path"] if isinstance(f, dict) else f
            desc = f.get("description", "") if isinstance(f, dict) else ""
            ftype = f.get("type", "") if isinstance(f, dict) else ""
            st.markdown(f"`{path}` — {desc}  _{ftype}_")

    with tab_files:
        if final_code:
            _EXT_LANG = {
                "py": "python", "js": "javascript", "ts": "typescript",
                "jsx": "javascript", "tsx": "typescript", "html": "html",
                "css": "css", "json": "json", "md": "markdown",
                "txt": "text", "sh": "bash", "yaml": "yaml", "yml": "yaml",
                "sql": "sql", "env": "bash",
            }

            selected = st.selectbox("Select a file to view:", list(final_code.keys()))
            if selected:
                ext = selected.rsplit(".", 1)[-1].lower() if "." in selected else "text"
                st.code(final_code[selected], language=_EXT_LANG.get(ext, "text"))

            st.divider()
            zip_buf = io.BytesIO()
            with zipfile.ZipFile(zip_buf, "w", zipfile.ZIP_DEFLATED) as zf:
                for fname, content in final_code.items():
                    zf.writestr(fname, content)

            project_name = accumulated.get("project_name", "project")
            st.download_button(
                label="⬇️ Download Project as ZIP",
                data=zip_buf.getvalue(),
                file_name=f"{project_name}.zip",
                mime="application/zip",
                type="primary",
            )

    with tab_debug:
        report = accumulated.get("debug_report", "")
        if report and report != "No issues found.":
            try:
                st.json(json.loads(report))
            except Exception:
                st.text(report)
        else:
            st.success("✅ No integration issues detected.")

elif generate and not prompt.strip():
    st.warning("Please enter a project description first.")
