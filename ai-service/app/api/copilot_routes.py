import asyncio
import json
import time
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from langchain_core.messages import AIMessage, HumanMessage
from pydantic import BaseModel, Field
from app.agents.copilot import get_copilot_graph
from app.core.security import get_current_user_id

router = APIRouter(prefix="/ai/chat", tags=["Agentic Career Copilot"])


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1)
    session_id: str = Field(default="default")
    application_id: str | None = None


def _sse_event(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


@router.post("/stream")
async def stream_copilot_chat(
    payload: ChatRequest,
    user_id: str = Depends(get_current_user_id),
):
    graph = get_copilot_graph()
    thread_id = f"{user_id}:{payload.session_id}"
    config = {"configurable": {"thread_id": thread_id}}

    initial_input = {
        "messages": [HumanMessage(content=payload.message)],
        "user_id": user_id,
        "application_id": payload.application_id,
        "mongo_context": {},
        "retrieved_docs": [],
    }

    async def event_generator():
        t0 = time.perf_counter()
        yield _sse_event("status", {"step": "Routing your request..."})

        final_answer = ""
        citations: list[str] = []
        follow_ups: list[str] = []

        # Stream node-by-node state updates from LangGraph
        for update in graph.stream(initial_input, config=config, stream_mode="updates"):
            if "supervisor_router" in update:
                intent = update["supervisor_router"].get("intent")
                yield _sse_event("status", {"step": f"Intent: {intent}"})

            if "mongo_tool_node" in update:
                yield _sse_event("status", {"step": "Checked your live applications & deadlines..."})

            if "rag_retriever_node" in update:
                docs = update["rag_retriever_node"].get("retrieved_docs", [])
                citations = list(dict.fromkeys(d["citation"] for d in docs))
                yield _sse_event("citations", {"citations": citations})

            if "response_synthesizer" in update:
                synth = update["response_synthesizer"]
                msgs = synth.get("messages", [])
                if msgs:
                    final_answer = str(msgs[-1].content)
                follow_ups = synth.get("follow_ups", [])

        # Stream answer chunks smoothly over SSE for responsive UI rendering
        words = final_answer.split(" ")
        for i in range(0, len(words), 4):
            chunk = " ".join(words[i : i + 4]) + (" " if i + 4 < len(words) else "")
            yield _sse_event("token", {"text": chunk})
            await asyncio.sleep(0.015)

        elapsed_ms = round((time.perf_counter() - t0) * 1000, 1)
        yield _sse_event("follow_ups", {"follow_ups": follow_ups})
        yield _sse_event("done", {"latency_ms": elapsed_ms, "citations": citations})

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/history/{session_id}")
def get_chat_history(
    session_id: str,
    user_id: str = Depends(get_current_user_id),
):
    graph = get_copilot_graph()
    thread_id = f"{user_id}:{session_id}"
    state_snapshot = graph.get_state({"configurable": {"thread_id": thread_id}})
    messages = state_snapshot.values.get("messages", []) if state_snapshot and state_snapshot.values else []

    formatted = []
    for m in messages:
        if isinstance(m, HumanMessage):
            formatted.append({"role": "user", "content": str(m.content)})
        elif isinstance(m, AIMessage):
            formatted.append({"role": "assistant", "content": str(m.content)})

    return {"success": True, "session_id": session_id, "messages": formatted}