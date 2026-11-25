import os
import threading
import time
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.encoders import jsonable_encoder
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

load_dotenv()

app = FastAPI(title="Self-Evolving MCP Agent API")
agent_lock = threading.Lock()
frontend_dist = Path(__file__).parent / "frontend" / "dist"


class AgentQuery(BaseModel):
    query: str = Field(min_length=1, max_length=500)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {
        "status": "online",
        "model": os.getenv("OLLAMA_MODEL", "qwen2.5:0.5b"),
    }


@app.post("/api/query")
def query_agent(request: AgentQuery) -> dict[str, Any]:
    query = request.query.strip()
    if not query:
        raise HTTPException(status_code=422, detail="Enter a request before running the agent.")

    started_at = time.perf_counter()
    try:
        with agent_lock:
            from agent import run_agent

            result = run_agent(query)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return {
        "query": query,
        "result": jsonable_encoder(result),
        "model": os.getenv("OLLAMA_MODEL", "qwen2.5:0.5b"),
        "elapsed_seconds": round(time.perf_counter() - started_at, 2),
    }


if frontend_dist.is_dir():
    app.mount("/", StaticFiles(directory=frontend_dist, html=True), name="frontend")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("api:app", host="127.0.0.1", port=8000)
