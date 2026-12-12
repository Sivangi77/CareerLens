from app.agents.mock_interviewer import _route_after_evaluation
from app.rag.chunkers import chunk_job_description, chunk_resume_profile
from app.rag.sparse import text_to_sparse_vector


def test_sparse_bm25_vector_non_empty_and_deterministic():
    v1 = text_to_sparse_vector("Built FastAPI LangGraph Qdrant RAG engine")
    v2 = text_to_sparse_vector("Built FastAPI LangGraph Qdrant RAG engine")
    assert len(v1.indices) > 0
    assert v1.indices == v2.indices
    assert v1.values == v2.values


def test_chunk_resume_and_jd_citations():
    resume_chunks = chunk_resume_profile(
        {
            "summary": "CS/AI builder",
            "skills": ["Python", "FastAPI"],
            "projects": [{"name": "CareerLens", "highlights": "Hybrid RAG"}],
        }
    )
    assert len(resume_chunks) == 3
    assert resume_chunks[2]["citation"] == "[Resume: Project 1 — CareerLens]"

    jd_chunks = chunk_job_description(
        application_id="app_1",
        company="Stripe",
        role="Backend Intern",
        job_description="Build distributed APIs in Python and Go.",
    )
    assert len(jd_chunks) == 1
    assert jd_chunks[0]["citation"] == "[JD: Stripe — Backend Intern]"


def test_mock_interview_routing_transitions():
    # Score < 3 without hint -> routes to follow_up_hint_node
    low_state = {
        "question_count": 1,
        "hint_active": False,
        "evaluations": [{"overall_score": 2}],
    }
    assert _route_after_evaluation(low_state) == "follow_up_hint_node"

    # Score < 3 AFTER hint already used -> advances to next question
    after_hint_state = {
        "question_count": 1,
        "hint_active": True,
        "evaluations": [{"overall_score": 2}],
    }
    assert _route_after_evaluation(after_hint_state) == "question_generator_node"

    # Score >= 3 and count == 5 -> transitions to scorecard_node
    done_state = {
        "question_count": 5,
        "hint_active": False,
        "evaluations": [{"overall_score": 4}],
    }
    assert _route_after_evaluation(done_state) == "scorecard_node"