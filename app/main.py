
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from fastapi.encoders import jsonable_encoder
from threading import Lock
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pathlib import Path
from test_stack.graph import run_browser_graph

app = FastAPI(
    title="Autobrowser Agent API",
    version="1.0.0"
)
BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"

app.mount(
    "/static",
    StaticFiles(directory=STATIC_DIR),
    name="static"
)
# One browser graph execution at a time
# This prevents concurrent tasks from sharing browser state.
browser_lock = Lock()


class TaskRequest(BaseModel):
    user_input: str
    target_text: str = ""


@app.get("/")
def home():
 return FileResponse(STATIC_DIR / "index.html")


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.post("/tasks/run")
def run_task(request: TaskRequest):

    if not browser_lock.acquire(blocking=False):
        raise HTTPException(
            status_code=409,
            detail="Another browser task is already running."
        )

    try:
        final_state = run_browser_graph(
            
            user_input=request.user_input,
            target_text=request.target_text
        )

        dom_result = final_state.get("dom_result")

        if hasattr(dom_result, "model_dump"):
            dom_result = dom_result.model_dump()
        elif hasattr(dom_result, "dict"):
            dom_result = dom_result.dict()

        return jsonable_encoder({
            "status": "completed",
            "user_input": request.user_input,
            "llm_outputs": final_state.get("llm_outputs", []),
            "dom_UI": final_state.get("dom_UI"),
            "dom_result": dom_result
        })

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Agent execution failed: {str(e)}"
        )

    finally:
        browser_lock.release()
