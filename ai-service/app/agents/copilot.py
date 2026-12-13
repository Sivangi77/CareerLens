import json
from functools import lru_cache
from typing import Annotated, Any, Literal, TypedDict
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from pydantic import BaseModel, Field
from app.core.config import settings
from app.db.checkpointer import MongoCheckpointer
from app.db.mongo_tools import (
    get_skill_gaps_and_study_plan,
    get_upcoming_deadlines,
    get_user_applications,
)
from app.rag.qdrant_store import hybrid_search


class CopilotState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]
    user_id: str
    application_id: str | None
    intent: Literal["portfolio_analytics", "rag_qa", "hybrid_both"]
    mongo_context: dict[str, Any]
    retrieved_docs: list[dict[str, Any]]
    follow_ups: list[str]


class RouteDecision(BaseModel):
    intent: Literal["portfolio_analytics", "rag_qa", "hybrid_both"] = Field(
        description=(
            "Choose 'portfolio_analytics' for deadlines, application statuses, match scores, or study plan progress; "
            "'rag_qa' for resume details, projects, job description requirements, or interview prep; "
            "'hybrid_both' when comparing user applications/gaps against resume or JD details."
        )
    )


class CopilotOutput(BaseModel):
    answer: str = Field(
        description="Helpful, concise, evidence-grounded markdown answer with inline citations like [Resume: Project 1] where applicable."
    )
    follow_ups: list[str] = Field(
        description="Exactly 3 short, actionable follow-up prompts the user might click next.",
        min_length=3,
        max_length=3,
    )


@lru_cache(maxsize=1)
def _get_llm() -> ChatGoogleGenerativeAI:
    return ChatGoogleGenerativeAI(
        model=settings.GEMINI_CHAT_MODEL,
        google_api_key=settings.GEMINI_API_KEY,
    )


def supervisor_router(state: CopilotState) -> dict[str, Any]:
    last_user_msg = next(
        (m.content for m in reversed(state["messages"]) if isinstance(m, HumanMessage)),
        "",
    )
    router_llm = _get_llm().with_structured_output(RouteDecision)
    decision: RouteDecision = router_llm.invoke(
        [
            SystemMessage(
                content=(
                    "You are the CareerLens Copilot supervisor router. Classify the user's request "
                    "into 'portfolio_analytics', 'rag_qa', or 'hybrid_both'."
                )
            ),
            HumanMessage(content=str(last_user_msg)),
        ]
    )
    return {"intent": decision.intent}


def _route_after_supervisor(state: CopilotState) -> str:
    if state["intent"] in ("portfolio_analytics", "hybrid_both"):
        return "mongo_tool_node"
    return "rag_retriever_node"


def mongo_tool_node(state: CopilotState) -> dict[str, Any]:
    uid = state["user_id"]
    app_id = state.get("application_id")
    apps = get_user_applications(uid)
    deadlines = get_upcoming_deadlines(uid, days_ahead=14)
    gaps_and_plans = get_skill_gaps_and_study_plan(uid, application_id=app_id)
    return {
        "mongo_context": {
            "applications": apps,
            "upcoming_deadlines_14d": deadlines,
            "skill_gaps_and_study_plans": gaps_and_plans,
        }
    }


def _route_after_mongo(state: CopilotState) -> str:
    if state["intent"] == "hybrid_both":
        return "rag_retriever_node"
    return "response_synthesizer"


def rag_retriever_node(state: CopilotState) -> dict[str, Any]:
    uid = state["user_id"]
    app_id = state.get("application_id")
    last_user_msg = str(
        next(
            (m.content for m in reversed(state["messages"]) if isinstance(m, HumanMessage)),
            "",
        )
    )

    hits: list[dict[str, Any]] = []
    for col in ("user_resumes", "job_descriptions", "prep_knowledge_base"):
        col_hits = hybrid_search(
            collection_name=col,
            user_id=uid,
            query=last_user_msg,
            limit=4,
            application_id=app_id if col == "job_descriptions" else None,
            include_shared_kb=(col == "prep_knowledge_base"),
        )
        hits.extend([h for h in col_hits if h["score"] >= 0.1])

    hits.sort(key=lambda x: x["score"], reverse=True)
    return {"retrieved_docs": hits[:6]}


def response_synthesizer(state: CopilotState) -> dict[str, Any]:
    mongo_ctx = state.get("mongo_context") or {}
    docs = state.get("retrieved_docs") or []

    evidence_blocks = []
    if mongo_ctx:
        evidence_blocks.append(
            f"### Live MongoDB Application Portfolio:\n{json.dumps(mongo_ctx, indent=2)}"
        )
    if docs:
        formatted_docs = "\n\n".join(
            f"{d['citation']} (score={d['score']}):\n{d['text']}" for d in docs
        )
        evidence_blocks.append(f"### Retrieved Resume & JD Evidence:\n{formatted_docs}")

    context_str = (
        "\n\n".join(evidence_blocks)
        if evidence_blocks
        else "No local resume/JD chunks matched this specific query."
    )

    system_prompt = (
        "You are CareerLens Copilot, a sharp career intelligence and interview-prep assistant.\n"
        "RULES:\n"
        "1. Always prioritize and cite the user's live MongoDB portfolio and retrieved Resume/JD evidence "
        "using exact bracketed citations (e.g., [Resume: Project 1 — CareerLens], [JD: Arm — Software Engineer Intern]).\n"
        "2. Never fabricate personal experience, projects, or metrics not in the user's records.\n"
        "3. When the user asks about company-specific interview topics, CS/electronics fundamentals, salary benchmarks, "
        "or tech stacks not detailed in their local files, use Google Search grounding to provide accurate, up-to-date guidance "
        "tailored to their target role—clearly distinguishing general/web prep guidance from their personal resume facts.\n\n"
        f"{context_str}"
    )

    # Enable live Google Search grounding (requires zero extra API keys)
    grounded_llm = _get_llm().bind_tools([{"google_search": {}}])
    history = state["messages"][-8:]
    ai_msg = grounded_llm.invoke([SystemMessage(content=system_prompt), *history])

    # Extract clean text across content blocks when search grounding is triggered
    raw_content = ai_msg.content
    if isinstance(raw_content, list):
        answer_text = "".join(
            block.get("text", "") if isinstance(block, dict) else str(block)
            for block in raw_content
        ).strip()
    else:
        answer_text = str(raw_content).strip()

    # Generate 3 clickable follow-up prompts
    followup_llm = _get_llm().with_structured_output(CopilotOutput)
    followup_res: CopilotOutput = followup_llm.invoke(
        [
            SystemMessage(
                content="Generate 3 short, high-value follow-up questions the candidate might ask next based on this answer."
            ),
            HumanMessage(content=answer_text),
        ]
    )

    return {
        "messages": [AIMessage(content=answer_text)],
        "follow_ups": followup_res.follow_ups,
    }

@lru_cache(maxsize=1)
def get_copilot_graph():
    builder = StateGraph(CopilotState)
    builder.add_node("supervisor_router", supervisor_router)
    builder.add_node("mongo_tool_node", mongo_tool_node)
    builder.add_node("rag_retriever_node", rag_retriever_node)
    builder.add_node("response_synthesizer", response_synthesizer)

    builder.add_edge(START, "supervisor_router")
    builder.add_conditional_edges(
        "supervisor_router",
        _route_after_supervisor,
        {
            "mongo_tool_node": "mongo_tool_node",
            "rag_retriever_node": "rag_retriever_node",
        },
    )
    builder.add_conditional_edges(
        "mongo_tool_node",
        _route_after_mongo,
        {
            "rag_retriever_node": "rag_retriever_node",
            "response_synthesizer": "response_synthesizer",
        },
    )
    builder.add_edge("rag_retriever_node", "response_synthesizer")
    builder.add_edge("response_synthesizer", END)

    checkpointer = MongoCheckpointer()
    return builder.compile(checkpointer=checkpointer)