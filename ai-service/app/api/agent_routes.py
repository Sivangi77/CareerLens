import uuid
from typing import Any
from fastapi import APIRouter, Depends, HTTPException
from langgraph.types import Command
from pydantic import BaseModel, Field
from app.agents.mock_interviewer import get_mock_interview_graph
from app.agents.resume_tailor import get_resume_tailor_graph
from app.core.security import get_current_user_id

router = APIRouter(prefix="/ai", tags=["Agentic Workflows (HITL & Mock Interview)"])


def _extract_interrupt_payload(graph, config: dict) -> dict[str, Any] | None:
    state = graph.get_state(config)
    if not state or not state.tasks:
        return None
    for task in state.tasks:
        if getattr(task, "interrupts", None):
            return task.interrupts[0].value
    return None


# ---------------- HITL RESUME TAILOR ENDPOINTS ----------------


class TailorStartRequest(BaseModel):
    application_id: str


class TailorResumeRequest(BaseModel):
    thread_id: str
    approved: bool
    tailored_bullets: list[dict[str, Any]] | None = None
    cover_letter_paragraph: str | None = None


@router.post("/tailor/start")
def start_resume_tailor(
    payload: TailorStartRequest,
    user_id: str = Depends(get_current_user_id),
):
    graph = get_resume_tailor_graph()
    thread_id = f"tailor:{user_id}:{payload.application_id}:{uuid.uuid4().hex[:8]}"
    config = {"configurable": {"thread_id": thread_id}}

    try:
        graph.invoke(
            {
                "user_id": user_id,
                "application_id": payload.application_id,
            },
            config=config,
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

    interrupt_data = _extract_interrupt_payload(graph, config)
    return {
        "success": True,
        "status": "awaiting_approval",
        "thread_id": thread_id,
        "proposal": interrupt_data,
    }


@router.post("/tailor/resume")
def resume_resume_tailor(
    payload: TailorResumeRequest,
    user_id: str = Depends(get_current_user_id),
):
    if not payload.thread_id.startswith(f"tailor:{user_id}:"):
        raise HTTPException(status_code=403, detail="Unauthorized thread access")

    graph = get_resume_tailor_graph()
    config = {"configurable": {"thread_id": payload.thread_id}}

    try:
        final_state = graph.invoke(
            Command(
                resume={
                    "approved": payload.approved,
                    "tailored_bullets": payload.tailored_bullets,
                    "cover_letter_paragraph": payload.cover_letter_paragraph,
                }
            ),
            config=config,
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

    return {
        "success": True,
        "status": final_state.get("approval_status", "completed"),
        "saved_record": final_state.get("saved_record"),
    }


# ---------------- ADAPTIVE MOCK INTERVIEWER ENDPOINTS ----------------


class InterviewStartRequest(BaseModel):
    application_id: str


class InterviewAnswerRequest(BaseModel):
    thread_id: str
    answer: str = Field(..., min_length=1)


@router.post("/interview/start")
def start_mock_interview(
    payload: InterviewStartRequest,
    user_id: str = Depends(get_current_user_id),
):
    graph = get_mock_interview_graph()
    thread_id = f"interview:{user_id}:{payload.application_id}:{uuid.uuid4().hex[:8]}"
    config = {"configurable": {"thread_id": thread_id}}

    try:
        graph.invoke(
            {
                "user_id": user_id,
                "application_id": payload.application_id,
            },
            config=config,
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

    prompt_data = _extract_interrupt_payload(graph, config)
    return {
        "success": True,
        "status": "in_progress",
        "thread_id": thread_id,
        "prompt": prompt_data,
    }


@router.post("/interview/answer")
def submit_interview_answer(
    payload: InterviewAnswerRequest,
    user_id: str = Depends(get_current_user_id),
):
    if not payload.thread_id.startswith(f"interview:{user_id}:"):
        raise HTTPException(status_code=403, detail="Unauthorized thread access")

    graph = get_mock_interview_graph()
    config = {"configurable": {"thread_id": payload.thread_id}}

    result = graph.invoke(
        Command(resume={"answer": payload.answer}),
        config=config,
    )

    next_prompt = _extract_interrupt_payload(graph, config)
    if next_prompt is not None:
        return {
            "success": True,
            "status": "in_progress",
            "thread_id": payload.thread_id,
            "prompt": next_prompt,
        }

    return {
        "success": True,
        "status": "completed",
        "thread_id": payload.thread_id,
        "scorecard": result.get("scorecard"),
        "evaluations": result.get("evaluations", []),
        "study_plan_steps_added": result.get("study_plan_steps_added", 0),
    }