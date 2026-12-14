from typing import Any
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from app.core.security import get_current_user_id, verify_internal_secret
from app.rag.chunkers import chunk_job_description, chunk_resume_profile
from app.rag.mongo_vector_store import (
    COLLECTION_JDS,
    COLLECTION_RESUMES,
    COLLECTION_RUBRICS,
    hybrid_search,
    upsert_chunks,
)

router = APIRouter(prefix="/ai", tags=["RAG Knowledge Engine"])

ALLOWED_COLLECTIONS = {COLLECTION_RESUMES, COLLECTION_JDS, COLLECTION_RUBRICS}


class ResumeIngestRequest(BaseModel):
    user_id: str
    file_name: str = "Resume"
    parsed_profile: dict[str, Any]


class JDIngestRequest(BaseModel):
    user_id: str
    application_id: str
    company: str
    role: str
    job_description: str
    notes: str = ""


class RetrieveRequest(BaseModel):
    query: str = Field(..., min_length=2)
    collections: list[str] = Field(
        default=[COLLECTION_RESUMES, COLLECTION_JDS, COLLECTION_RUBRICS]
    )
    application_id: str | None = None
    top_k: int = Field(default=5, ge=1, le=15)
    min_score: float = Field(default=0.15, ge=0.0, le=1.0)


@router.post("/ingest/resume", dependencies=[Depends(verify_internal_secret)])
def ingest_resume(payload: ResumeIngestRequest):
    chunks = chunk_resume_profile(payload.parsed_profile, payload.file_name)
    count = upsert_chunks(
        collection_name=COLLECTION_RESUMES,
        user_id=payload.user_id,
        chunks=chunks,
    )
    return {"success": True, "collection": COLLECTION_RESUMES, "chunks_indexed": count}


@router.post("/ingest/jd", dependencies=[Depends(verify_internal_secret)])
def ingest_jd(payload: JDIngestRequest):
    chunks = chunk_job_description(
        application_id=payload.application_id,
        company=payload.company,
        role=payload.role,
        job_description=payload.job_description,
        notes=payload.notes,
    )
    count = upsert_chunks(
        collection_name=COLLECTION_JDS,
        user_id=payload.user_id,
        chunks=chunks,
    )
    return {"success": True, "collection": COLLECTION_JDS, "chunks_indexed": count}


@router.post("/retrieve")
def retrieve_context(
    payload: RetrieveRequest,
    user_id: str = Depends(get_current_user_id),
):
    all_hits: list[dict] = []
    for col in payload.collections:
        if col not in ALLOWED_COLLECTIONS:
            continue
        hits = hybrid_search(
            collection_name=col,
            user_id=user_id,
            query=payload.query,
            top_k=payload.top_k,
            application_id=payload.application_id if col == COLLECTION_JDS else None,
        )
        all_hits.extend([h for h in hits if h["score"] >= payload.min_score])

    all_hits.sort(key=lambda x: x["score"], reverse=True)
    return {
        "success": True,
        "user_id": user_id,
        "results": all_hits[: payload.top_k],
    }