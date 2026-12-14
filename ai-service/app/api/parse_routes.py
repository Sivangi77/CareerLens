from typing import Any
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel, Field
from app.chains.document_chains import (
    analyze_jd_with_langchain,
    generate_interview_questions_with_langchain,
    generate_skill_gaps_with_langchain,
    generate_study_plan_with_langchain,
    parse_pdf_resume_with_langchain,
)
from app.core.security import verify_internal_secret

router = APIRouter(
    prefix="/ai/parse",
    tags=["LangChain Document & Structured Extraction"],
    dependencies=[Depends(verify_internal_secret)],
)


@router.post("/resume")
async def parse_resume_pdf(file: UploadFile = File(...)):
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")
    pdf_bytes = await file.read()
    parsed_profile, chunk_count = parse_pdf_resume_with_langchain(pdf_bytes)
    return {
        "success": True,
        "parsed_profile": parsed_profile,
        "chunk_count": chunk_count,
    }


class JDRequest(BaseModel):
    job_description: str = Field(..., min_length=10)


@router.post("/jd")
def parse_jd(payload: JDRequest):
    analysis, chunk_count = analyze_jd_with_langchain(payload.job_description)
    return {
        "success": True,
        "analysis": analysis,
        "chunk_count": chunk_count,
    }


class PreparationContextRequest(BaseModel):
    data: dict[str, Any]


@router.post("/skill-gaps")
def parse_skill_gaps(payload: PreparationContextRequest):
    return {
        "success": True,
        "result": generate_skill_gaps_with_langchain(payload.data),
    }


@router.post("/study-plan")
def parse_study_plan(payload: PreparationContextRequest):
    return {
        "success": True,
        "result": generate_study_plan_with_langchain(payload.data),
    }


@router.post("/interview-questions")
def parse_interview_questions(payload: PreparationContextRequest):
    return {
        "success": True,
        "result": generate_interview_questions_with_langchain(payload.data),
    }