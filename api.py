import json
import os

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from core.graph import build_graph

# ── app setup ─────────────────────────────────────────────────────────────────
app = FastAPI(
    title="Multi-Agent Coding Assistant API",
    description="Converts natural language prompts into multi-file code projects.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],   # tighten this to your Streamlit URL in production
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── schemas ───────────────────────────────────────────────────────────────────
class GenerateRequest(BaseModel):
    prompt: str

class GenerateResponse(BaseModel):
    project_name: str
    plan: dict
    architecture: dict
    files: dict          # { "filename": "code content" }
    debug_report: str


# ── routes ────────────────────────────────────────────────────────────────────
@app.get("/")
def root():
    return {"status": "ok", "message": "Multi-Agent Coding Assistant API is running."}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/generate", response_model=GenerateResponse)
def generate(request: GenerateRequest):
    """
    Run the full pipeline (Planner → Architect → Coder → Reviewer → Debugger)
    and return all generated files in a single response.
    """
    if not request.prompt.strip():
        raise HTTPException(status_code=400, detail="Prompt cannot be empty.")

    try:
        graph = build_graph()
        result = graph.invoke({"input": request.prompt.strip()})
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))

    files = result.get("final_code") or result.get("code", {})

    return GenerateResponse(
        project_name=result.get("project_name", "project"),
        plan=result.get("plan", {}),
        architecture=result.get("architecture", {}),
        files=files,
        debug_report=result.get("debug_report", ""),
    )


@app.post("/generate/stream")
def generate_stream(request: GenerateRequest):
    """
    Same pipeline but streams each agent's completion as a Server-Sent Event.
    Frontend receives real-time step updates.

    SSE format:
      data: {"step": "planner", "plan": {...}}
      data: {"step": "architect", "architecture": {...}}
      ...
      data: {"step": "done", "files": {...}}
    """
    if not request.prompt.strip():
        raise HTTPException(status_code=400, detail="Prompt cannot be empty.")

    def event_stream():
        try:
            graph = build_graph()
            accumulated: dict = {}

            for event in graph.stream({"input": request.prompt.strip()}):
                node_name = next(iter(event))
                node_state = event[node_name]
                accumulated.update(node_state)

                # Send lightweight progress event (no giant code blobs mid-stream)
                payload: dict = {"step": node_name}

                if node_name == "planner":
                    payload["plan"] = node_state.get("plan", {})
                elif node_name == "architect":
                    payload["architecture"] = node_state.get("architecture", {})
                elif node_name == "coder":
                    payload["files_count"] = len(node_state.get("code", {}))
                elif node_name == "reviewer":
                    payload["files_count"] = len(node_state.get("final_code", {}))
                elif node_name == "debugger":
                    payload["debug_report"] = node_state.get("debug_report", "")

                yield f"data: {json.dumps(payload)}\n\n"

            # Final event with all generated files
            files = accumulated.get("final_code") or accumulated.get("code", {})
            final = {
                "step": "done",
                "project_name": accumulated.get("project_name", "project"),
                "files": files,
                "debug_report": accumulated.get("debug_report", ""),
            }
            yield f"data: {json.dumps(final)}\n\n"

        except Exception as exc:
            error = {"step": "error", "message": str(exc)}
            yield f"data: {json.dumps(error)}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")


# ── local run ─────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8000))
    uvicorn.run("api:app", host="0.0.0.0", port=port, reload=True)
