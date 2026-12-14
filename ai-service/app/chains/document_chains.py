import json
import os
import tempfile
from functools import lru_cache
from typing import Any, Literal
from langchain_community.document_loaders import PyPDFLoader
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pydantic import BaseModel, Field
from app.core.config import settings


@lru_cache(maxsize=1)
def _get_llm() -> ChatGoogleGenerativeAI:
    return ChatGoogleGenerativeAI(
        model=settings.GEMINI_CHAT_MODEL,
        google_api_key=settings.GEMINI_API_KEY,
        temperature=0.1,
    )


# ---------------- 1. RESUME PARSING (PyPDFLoader + Splitter + Pydantic) ----------------


class ResumeExperienceItem(BaseModel):
    company: str = ""
    role: str = ""
    startDate: str = ""
    endDate: str = ""
    description: str = ""


class ResumeEducationItem(BaseModel):
    institution: str = ""
    degree: str = ""
    field: str = ""
    startDate: str = ""
    endDate: str = ""


class ResumeProjectItem(BaseModel):
    name: str = ""
    description: str = ""
    technologies: list[str] = Field(default_factory=list)


class ParsedResumeProfile(BaseModel):
    summary: str = ""
    skills: list[str] = Field(default_factory=list)
    experience: list[ResumeExperienceItem] = Field(default_factory=list)
    education: list[ResumeEducationItem] = Field(default_factory=list)
    projects: list[ResumeProjectItem] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)


def parse_pdf_resume_with_langchain(pdf_bytes: bytes) -> tuple[dict[str, Any], int]:
    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
        tmp.write(pdf_bytes)
        tmp_path = tmp.name

    try:
        loader = PyPDFLoader(tmp_path)
        pages = loader.load()

        splitter = RecursiveCharacterTextSplitter(
            chunk_size=1200,
            chunk_overlap=150,
            separators=["\n\n", "\n", "•", " ", ""],
        )
        split_docs = splitter.split_documents(pages)
        chunks = [d.page_content.strip() for d in split_docs if d.page_content.strip()]
        full_text = "\n\n".join(chunks)

        structured_llm = _get_llm().with_structured_output(ParsedResumeProfile)
        profile: ParsedResumeProfile = structured_llm.invoke(
            "Extract structured information from the following resume.\n"
            "Rules:\n"
            "- Only use information explicitly present in the resume.\n"
            "- Do not invent or assume information.\n"
            "- If information is missing, return an empty string or empty array.\n"
            "- Keep descriptions concise.\n\n"
            f"Resume:\n{full_text}"
        )
        return profile.model_dump(), len(chunks)
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)


# ---------------- 2. JOB DESCRIPTION ANALYSIS ----------------


class JobAnalysisSchema(BaseModel):
    requiredSkills: list[str] = Field(default_factory=list)
    preferredSkills: list[str] = Field(default_factory=list)
    experience: str = ""
    education: str = ""
    responsibilities: list[str] = Field(default_factory=list)
    keywords: list[str] = Field(default_factory=list)
    roleCategory: str = ""
    confidence: float = 0.8


def analyze_jd_with_langchain(job_description: str) -> tuple[dict[str, Any], int]:
    splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=120)
    chunks = splitter.split_text(job_description)

    structured_llm = _get_llm().with_structured_output(JobAnalysisSchema)
    analysis: JobAnalysisSchema = structured_llm.invoke(
        "Extract structured information from the following job description.\n"
        "Rules:\n"
        "- Only use information explicitly present in the job description.\n"
        "- Do not invent or assume information.\n"
        "- If information is missing, return an empty string or empty array.\n"
        "- Keep extracted information concise.\n"
        "- Separate required skills from preferred/nice-to-have skills.\n\n"
        f"Job Description:\n{job_description}"
    )
    return analysis.model_dump(), len(chunks)


# ---------------- 3. SKILL GAP RECOMMENDATIONS ----------------


class SkillGapItem(BaseModel):
    skill: str
    priority: Literal["high", "medium", "low"]
    gapType: Literal["missing", "partial"]
    reason: str
    recommendation: str


class SkillGapSchema(BaseModel):
    recommendations: list[SkillGapItem] = Field(default_factory=list)


def generate_skill_gaps_with_langchain(payload: dict[str, Any]) -> dict[str, Any]:
    structured_llm = _get_llm().with_structured_output(SkillGapSchema)
    res: SkillGapSchema = structured_llm.invoke(
        "Generate personalized skill-gap recommendations for a job application.\n"
        "Use ONLY the structured information provided below. Do not invent skills or background.\n"
        "Focus primarily on missing and partial skills. Give higher priority to missing required skills.\n\n"
        f"Input Data:\n{json.dumps(payload, indent=2)}"
    )
    return res.model_dump()


# ---------------- 4. STUDY PLAN GENERATION ----------------


class StudyStepItem(BaseModel):
    order: int
    skill: str
    focus: str
    tasks: list[str] = Field(default_factory=list)


class StudyPlanSchema(BaseModel):
    overview: str = ""
    steps: list[StudyStepItem] = Field(default_factory=list)


def generate_study_plan_with_langchain(payload: dict[str, Any]) -> dict[str, Any]:
    structured_llm = _get_llm().with_structured_output(StudyPlanSchema)
    res: StudyPlanSchema = structured_llm.invoke(
        "Create a practical study plan for this job application using ONLY the supplied data.\n"
        "Rules:\n"
        "- Prioritize missing required skills before partial skills.\n"
        "- Every step's skill must come from missingSkills or partialSkills.\n"
        "- Organize steps in a logical preparation order with concrete study tasks.\n\n"
        f"Input Data:\n{json.dumps(payload, indent=2)}"
    )
    return res.model_dump()


# ---------------- 5. INTERVIEW QUESTION GENERATION ----------------


class InterviewQuestionItem(BaseModel):
    question: str
    category: Literal["technical", "behavioral", "role-specific"]
    reason: str


class InterviewQuestionsSchema(BaseModel):
    questions: list[InterviewQuestionItem] = Field(default_factory=list)


def generate_interview_questions_with_langchain(payload: dict[str, Any]) -> dict[str, Any]:
    structured_llm = _get_llm().with_structured_output(InterviewQuestionsSchema)
    res: InterviewQuestionsSchema = structured_llm.invoke(
        "Generate practical, concise interview questions for this job application using ONLY the supplied data.\n"
        "Focus on required skills, role responsibilities, and identified skill gaps.\n\n"
        f"Input Data:\n{json.dumps(payload, indent=2)}"
    )
    return res.model_dump()