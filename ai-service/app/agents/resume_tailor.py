from functools import lru_cache
from typing import Any, TypedDict
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt
from pydantic import BaseModel, Field
from app.core.config import settings
from app.db.checkpointer import MongoCheckpointer
from app.db.mongo_tools import (
    get_application_and_resume,
    save_tailored_application_version,
)
from app.tools.github_inspector import (
    extract_github_username,
    inspect_github_repos,
)
from app.rag.mongo_vector_store import COLLECTION_JDS, COLLECTION_RESUMES, hybrid_search


class BulletRewrite(BaseModel):
    section: str = Field(description="e.g., 'Project 1 — CareerLens' or 'Experience 1'")
    original_bullet: str = Field(description="Exact or faithful summary of the existing resume point")
    tailored_bullet: str = Field(
        description="Rewritten action-metric bullet aligned to JD keywords WITHOUT inventing any new skills or fake metrics"
    )
    rationale: str = Field(description="Why this wording bridges a specific JD requirement")


class TailorDraftOutput(BaseModel):
    identified_gaps: list[str] = Field(
        description="Top 3–5 missing or under-emphasized JD keywords/competencies"
    )
    tailored_bullets: list[BulletRewrite] = Field(
        description="3 to 5 high-impact side-by-side bullet rewrites grounded strictly in the user's real resume",
        min_length=1,
        max_length=5,
    )
    cover_letter_paragraph: str = Field(
        description="One concise, high-signal 4–5 sentence cover letter paragraph tailored to this company & role"
    )


class TailorState(TypedDict):
    user_id: str
    application_id: str
    context_bundle: dict[str, Any]
    rag_evidence: list[dict[str, Any]]
    identified_gaps: list[str]
    tailored_bullets: list[dict[str, Any]]
    cover_letter_paragraph: str
    approval_status: str
    saved_record: dict[str, Any]


@lru_cache(maxsize=1)
def _get_llm() -> ChatGoogleGenerativeAI:
    return ChatGoogleGenerativeAI(
        model=settings.GEMINI_CHAT_MODEL,
        google_api_key=settings.GEMINI_API_KEY,
    )


def analyze_gap_node(state: TailorState) -> dict[str, Any]:
    uid = state["user_id"]
    app_id = state["application_id"]
    bundle = get_application_and_resume(uid, app_id)

    app_info = bundle["application"]
    gh_username = extract_github_username(bundle.get("parsedProfile", {}))
    bundle["github_repos"] = inspect_github_repos(gh_username) if gh_username else []
    query = f"{app_info['role']} {app_info['company']} {' '.join(bundle['jobAnalysis']['requiredSkills'])}"
    resume_hits = hybrid_search(
        collection_name=COLLECTION_RESUMES,
        user_id=uid,
        query=query,
        top_k=5,
    )
    jd_hits = hybrid_search(
        collection_name=COLLECTION_JDS,
        user_id=uid,
        query=query,
        top_k=4,
        application_id=app_id,
    )

    return {
        "context_bundle": bundle,
        "rag_evidence": resume_hits + jd_hits,
    }


def draft_bullets_node(state: TailorState) -> dict[str, Any]:
    bundle = state["context_bundle"]
    app_info = bundle["application"]
    profile = bundle["parsedProfile"]
    analysis = bundle["jobAnalysis"]

    rag_text = "\n".join(
        f"{d['citation']}: {d['text']}" for d in state.get("rag_evidence", [])
    )

    system_prompt = (
        "You are an ethical, precision resume strategist. Your job is to tailor a candidate's existing resume bullets "
        "and write one targeted cover letter paragraph for a specific job application.\n"
        "STRICT NON-FABRICATION RULE:\n"
        "- Ground EVERY tailored bullet strictly in the candidate's actual projects, experience, and skills provided below.\n"
        "- NEVER invent technologies, employers, certifications, or numerical metrics that do not appear in the candidate's profile.\n"
        "- Instead, reframe existing achievements using the target JD's terminology and highlight transferable architecture/impact."
    )

    
    user_prompt = (
        f"TARGET APPLICATION:\nCompany: {app_info['company']}\nRole: {app_info['role']}\n"
        f"Required Skills: {analysis['requiredSkills']}\nPreferred Skills: {analysis['preferredSkills']}\n"
        f"Job Description:\n{app_info['jobDescription']}\n\n"
        f"CANDIDATE PARSED RESUME PROFILE:\n{profile}\n\n"
        f"VERIFIED GITHUB REPOSITORIES:\n{bundle.get('github_repos', [])}\n\n"
        f"RETRIEVED QDRANT EVIDENCE:\n{rag_text}"
    )

    structured_llm = _get_llm().with_structured_output(TailorDraftOutput)
    draft: TailorDraftOutput = structured_llm.invoke(
        [SystemMessage(content=system_prompt), HumanMessage(content=user_prompt)]
    )

    return {
        "identified_gaps": draft.identified_gaps,
        "tailored_bullets": [b.model_dump() for b in draft.tailored_bullets],
        "cover_letter_paragraph": draft.cover_letter_paragraph,
    }


def human_approval_interrupt(state: TailorState) -> dict[str, Any]:
    """
    Pauses LangGraph execution and returns the proposed diff to the client.
    Resumes when POST /ai/tailor/resume sends Command(resume=decision_payload).
    """
    decision = interrupt(
        {
            "type": "resume_tailor_approval",
            "application_id": state["application_id"],
            "identified_gaps": state["identified_gaps"],
            "tailored_bullets": state["tailored_bullets"],
            "cover_letter_paragraph": state["cover_letter_paragraph"],
        }
    )

    approved = bool(decision.get("approved", False))
    if not approved:
        return {"approval_status": "rejected"}

    # Allow user to optionally edit bullets or cover letter before approving
    final_bullets = decision.get("tailored_bullets") or state["tailored_bullets"]
    final_cover = decision.get("cover_letter_paragraph") or state["cover_letter_paragraph"]

    return {
        "approval_status": "approved",
        "tailored_bullets": final_bullets,
        "cover_letter_paragraph": final_cover,
    }


def _route_after_approval(state: TailorState) -> str:
    if state.get("approval_status") == "approved":
        return "commit_changes_node"
    return END


def commit_changes_node(state: TailorState) -> dict[str, Any]:
    saved = save_tailored_application_version(
        user_id=state["user_id"],
        application_id=state["application_id"],
        tailored_bullets=state["tailored_bullets"],
        cover_letter_paragraph=state["cover_letter_paragraph"],
    )
    return {"saved_record": saved}


@lru_cache(maxsize=1)
def get_resume_tailor_graph():
    builder = StateGraph(TailorState)
    builder.add_node("analyze_gap_node", analyze_gap_node)
    builder.add_node("draft_bullets_node", draft_bullets_node)
    builder.add_node("human_approval_interrupt", human_approval_interrupt)
    builder.add_node("commit_changes_node", commit_changes_node)

    builder.add_edge(START, "analyze_gap_node")
    builder.add_edge("analyze_gap_node", "draft_bullets_node")
    builder.add_edge("draft_bullets_node", "human_approval_interrupt")
    builder.add_conditional_edges(
        "human_approval_interrupt",
        _route_after_approval,
        {
            "commit_changes_node": "commit_changes_node",
            END: END,
        },
    )
    builder.add_edge("commit_changes_node", END)

    return builder.compile(checkpointer=MongoCheckpointer())