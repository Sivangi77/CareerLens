from functools import lru_cache
from typing import Any, Literal, TypedDict
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt
from pydantic import BaseModel, Field
from app.core.config import settings
from app.db.checkpointer import MongoCheckpointer
from app.db.mongo_tools import (
    append_weak_topics_to_study_plan,
    get_application_and_resume,
)


class GeneratedQuestion(BaseModel):
    question: str = Field(description="One clear, realistic technical or behavioral interview question")
    target_topic: str = Field(description="The specific skill, system design concept, or project being tested")


class AnswerEvaluation(BaseModel):
    clarity_score: int = Field(ge=1, le=5)
    depth_score: int = Field(ge=1, le=5)
    correctness_score: int = Field(ge=1, le=5)
    overall_score: int = Field(ge=1, le=5, description="Holistic 1-5 rubric score")
    feedback: str = Field(description="Concise 2-3 sentence constructive critique")
    weak_concept: str | None = Field(
        default=None,
        description="Specific technical concept to study if overall_score <= 3, else null",
    )


class FollowUpHint(BaseModel):
    hint: str = Field(description="A brief Socratic nudge without giving away the full answer")
    probing_question: str = Field(description="A slightly simpler, focused follow-up question")


class FinalScorecard(BaseModel):
    readiness_score: int = Field(ge=0, le=100)
    strengths: list[str]
    weak_areas: list[str]
    verdict_summary: str


class InterviewState(TypedDict):
    user_id: str
    application_id: str
    company: str
    role: str
    context_summary: str
    difficulty: Literal["easy", "medium", "hard"]
    question_count: int
    hint_active: bool
    current_question: str
    current_topic: str
    latest_answer: str
    evaluations: list[dict[str, Any]]
    weak_concepts: list[str]
    scorecard: dict[str, Any]
    study_plan_steps_added: int


@lru_cache(maxsize=1)
def _get_llm() -> ChatGoogleGenerativeAI:
    return ChatGoogleGenerativeAI(
        model=settings.GEMINI_CHAT_MODEL,
        google_api_key=settings.GEMINI_API_KEY,
    )


def init_interview_node(state: InterviewState) -> dict[str, Any]:
    bundle = get_application_and_resume(state["user_id"], state["application_id"])
    app_info = bundle["application"]
    profile = bundle["parsedProfile"]
    analysis = bundle["jobAnalysis"]

    summary = (
        f"Company: {app_info['company']} | Role: {app_info['role']}\n"
        f"Required Skills: {analysis['requiredSkills']}\n"
        f"Preferred Skills: {analysis['preferredSkills']}\n"
        f"Candidate Skills: {profile.get('skills', [])}\n"
        f"Candidate Projects: {profile.get('projects', [])}"
    )
    return {
        "company": app_info["company"],
        "role": app_info["role"],
        "context_summary": summary,
        "difficulty": "medium",
        "question_count": 0,
        "hint_active": False,
        "evaluations": [],
        "weak_concepts": [],
    }


def question_generator_node(state: InterviewState) -> dict[str, Any]:
    q_num = state["question_count"] + 1
    asked_topics = [e.get("topic") for e in state.get("evaluations", [])]

    q_llm = _get_llm().with_structured_output(GeneratedQuestion)
    gen: GeneratedQuestion = q_llm.invoke(
        [
            SystemMessage(
                content=(
                    f"You are a senior technical interviewer at {state['company']} interviewing for {state['role']}. "
                    f"Generate Question #{q_num} of 5 at '{state['difficulty']}' difficulty. "
                    "Target either a required skill gap or deep architecture trade-offs from the candidate's projects. "
                    f"Avoid repeating already-covered topics: {asked_topics}."
                )
            ),
            HumanMessage(content=state["context_summary"]),
        ]
    )

    # Pause graph and send question to user; resume receives {"answer": "..."}
    user_reply = interrupt(
        {
            "type": "interview_question",
            "question_number": q_num,
            "total_questions": 5,
            "difficulty": state["difficulty"],
            "topic": gen.target_topic,
            "question": gen.question,
            "previous_feedback": state["evaluations"][-1]["feedback"] if state.get("evaluations") else None,
        }
    )

    return {
        "question_count": q_num,
        "hint_active": False,
        "current_question": gen.question,
        "current_topic": gen.target_topic,
        "latest_answer": str(user_reply.get("answer", "")),
    }


def evaluate_answer_node(state: InterviewState) -> dict[str, Any]:
    eval_llm = _get_llm().with_structured_output(AnswerEvaluation)
    ev: AnswerEvaluation = eval_llm.invoke(
        [
            SystemMessage(
                content=(
                    "Grade the candidate's interview response strictly on a 1–5 rubric "
                    "(1=incorrect/empty, 2=superficial/major gaps, 3=acceptable baseline, 4=strong with trade-offs, 5=exceptional senior depth)."
                )
            ),
            HumanMessage(
                content=(
                    f"Role: {state['company']} — {state['role']}\n"
                    f"Topic: {state['current_topic']} (Difficulty: {state['difficulty']})\n"
                    f"Question: {state['current_question']}\n"
                    f"Candidate Answer: {state['latest_answer']}"
                )
            ),
        ]
    )

    eval_record = {
        "question_number": state["question_count"],
        "topic": state["current_topic"],
        "difficulty": state["difficulty"],
        "question": state["current_question"],
        "answer": state["latest_answer"],
        **ev.model_dump(),
    }

    weak = list(state.get("weak_concepts", []))
    if ev.weak_concept:
        weak.append(ev.weak_concept)

    # Adjust difficulty for next question if not looping to hint
    next_diff = state["difficulty"]
    if ev.overall_score >= 4:
        next_diff = "hard"
    elif ev.overall_score == 3:
        next_diff = "medium"

    return {
        "evaluations": [*state.get("evaluations", []), eval_record],
        "weak_concepts": weak,
        "difficulty": next_diff,
    }


def _route_after_evaluation(state: InterviewState) -> str:
    latest_eval = state["evaluations"][-1]
    score = latest_eval["overall_score"]

    # If score < 3 and we haven't already given a hint on this question, loop to hint node
    if score < 3 and not state.get("hint_active", False):
        return "follow_up_hint_node"

    if state["question_count"] < 5:
        return "question_generator_node"

    return "scorecard_node"


def follow_up_hint_node(state: InterviewState) -> dict[str, Any]:
    latest_eval = state["evaluations"][-1]
    hint_llm = _get_llm().with_structured_output(FollowUpHint)
    hint_out: FollowUpHint = hint_llm.invoke(
        [
            SystemMessage(
                content=(
                    "The candidate struggled on this interview question. Provide a supportive Socratic hint "
                    "and ask a slightly simpler probing follow-up question on the same concept."
                )
            ),
            HumanMessage(
                content=(
                    f"Original Question: {state['current_question']}\n"
                    f"Candidate's Weak Answer: {state['latest_answer']}\n"
                    f"Evaluator Critique: {latest_eval['feedback']}"
                )
            ),
        ]
    )

    user_reply = interrupt(
        {
            "type": "interview_follow_up_hint",
            "question_number": state["question_count"],
            "total_questions": 5,
            "difficulty": "easy",
            "topic": state["current_topic"],
            "hint": hint_out.hint,
            "question": hint_out.probing_question,
            "previous_feedback": latest_eval["feedback"],
        }
    )

    return {
        "hint_active": True,
        "difficulty": "easy",
        "current_question": hint_out.probing_question,
        "latest_answer": str(user_reply.get("answer", "")),
    }


def scorecard_node(state: InterviewState) -> dict[str, Any]:
    evals = state.get("evaluations", [])
    weak_topics = list(dict.fromkeys(state.get("weak_concepts", [])))

    sc_llm = _get_llm().with_structured_output(FinalScorecard)
    card: FinalScorecard = sc_llm.invoke(
        [
            SystemMessage(
                content="Synthesize a final candidate mock-interview readiness scorecard from the 5 question evaluations."
            ),
            HumanMessage(
                content=f"Company: {state['company']} | Role: {state['role']}\nEvaluations: {evals}"
            ),
        ]
    )

    combined_weak = list(dict.fromkeys([*weak_topics, *card.weak_areas]))
    added_count = append_weak_topics_to_study_plan(
        application_id=state["application_id"],
        company=state["company"],
        role=state["role"],
        weak_topics=combined_weak,
    )

    return {
        "scorecard": card.model_dump(),
        "study_plan_steps_added": added_count,
    }


@lru_cache(maxsize=1)
def get_mock_interview_graph():
    builder = StateGraph(InterviewState)
    builder.add_node("init_interview_node", init_interview_node)
    builder.add_node("question_generator_node", question_generator_node)
    builder.add_node("evaluate_answer_node", evaluate_answer_node)
    builder.add_node("follow_up_hint_node", follow_up_hint_node)
    builder.add_node("scorecard_node", scorecard_node)

    builder.add_edge(START, "init_interview_node")
    builder.add_edge("init_interview_node", "question_generator_node")
    builder.add_edge("question_generator_node", "evaluate_answer_node")
    builder.add_conditional_edges(
        "evaluate_answer_node",
        _route_after_evaluation,
        {
            "follow_up_hint_node": "follow_up_hint_node",
            "question_generator_node": "question_generator_node",
            "scorecard_node": "scorecard_node",
        },
    )
    builder.add_edge("follow_up_hint_node", "evaluate_answer_node")
    builder.add_edge("scorecard_node", END)

    return builder.compile(checkpointer=MongoCheckpointer())