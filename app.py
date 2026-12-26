from contextlib import asynccontextmanager
from pathlib import Path
import traceback

import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field

from backend import (
    FeedbackRejected,
    GuardrailUnavailable,
    NoPendingApproval,
    close_travel_graph,
    initialize_travel_graph,
    resume_travel_agent,
    run_travel_agent,
)

BASE_DIR = Path(__file__).resolve().parent

@asynccontextmanager
async def lifespan(app: FastAPI):
    await initialize_travel_graph()
    try:
        yield
    finally:
        await close_travel_graph()


def error(status: int, message: str) -> JSONResponse:
    return JSONResponse(status_code=status, content={"success": False, "error": message})


app = FastAPI(
    lifespan=lifespan,
    title="TripMate AI",
    description=(
        "LangGraph Multi-Agent Travel Planner with Supervisor, Guardrails, "
        "Human-in-the-Loop, and FastAPI Frontend"
    ),
    version="2.0.0",
)

app.mount(
    "/static",
    StaticFiles(directory=str(BASE_DIR / "static")),
    name="static",
)

templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))


class TravelRequest(BaseModel):
    # Length limits are the first guardrail: they stop oversized input early.
    message: str = Field(max_length=2000)
    thread_id: str | None = Field(default=None, max_length=100)


class ApprovalRequest(BaseModel):
    thread_id: str = Field(min_length=1, max_length=100)
    approved: bool
    feedback: str = Field(default="", max_length=1000)


@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={},
    )


@app.post("/api/travel")
async def travel_planner(request_data: TravelRequest):
    user_message = request_data.message.strip()

    if not user_message:
        return error(400, "Message cannot be empty.")

    try:
        result = await run_travel_agent(user_message, request_data.thread_id)
        return {"success": True, **result}
    except GuardrailUnavailable as exc:
        return error(503, str(exc))
    except Exception:
        traceback.print_exc()
        return error(500, "Travel planning failed. Please try again.")


@app.post("/api/travel/approve")
async def approve_travel_plan(request_data: ApprovalRequest):
    if not request_data.approved and not request_data.feedback.strip():
        return error(400, "Please provide revision feedback when rejecting the draft.")

    try:
        result = await resume_travel_agent(
            request_data.thread_id,
            request_data.approved,
            request_data.feedback,
        )
        return {"success": True, **result}
    except FeedbackRejected as exc:
        return error(400, str(exc))
    except NoPendingApproval as exc:
        return error(409, str(exc))
    except GuardrailUnavailable as exc:
        return error(503, str(exc))
    except Exception:
        traceback.print_exc()
        return error(500, "Could not resume your plan. Please try again.")


@app.get("/health")
async def health_check():
    return {
        "status": "ok",
        "message": "TripMate AI API is running",
        "features": [
            "supervisor_agent",
            "input_guardrail",
            "human_in_the_loop",
        ],
    }


@app.get("/favicon.ico")
async def favicon():
    return JSONResponse(content={})


if __name__ == "__main__":
    uvicorn.run(
        "app:app",
        host="127.0.0.1",
        port=8000,
        reload=True,
    )