from datetime import datetime, timezone, timedelta
from functools import lru_cache
from typing import Any
from bson import ObjectId
from pymongo import MongoClient
from app.core.config import settings


@lru_cache(maxsize=1)
def get_mongo_db():
    client = MongoClient(settings.MONGODB_URI)
    return client.get_default_database(default="test")


def _to_oid(id_str: str) -> ObjectId | str:
    return ObjectId(id_str) if ObjectId.is_valid(id_str) else id_str


def get_user_applications(user_id: str, max_match_score: float | None = None) -> list[dict[str, Any]]:
    db = get_mongo_db()
    query: dict[str, Any] = {"userId": _to_oid(user_id)}
    if max_match_score is not None:
        query["matchScore"] = {"$ne": None, "$lt": max_match_score}

    docs = list(db["applications"].find(query).sort("createdAt", -1).limit(30))
    results = []
    for d in docs:
        deadline = d.get("deadline")
        results.append(
            {
                "application_id": str(d["_id"]),
                "company": d.get("company", ""),
                "role": d.get("role", ""),
                "status": d.get("status", "Applied"),
                "matchScore": d.get("matchScore"),
                "deadline": deadline.isoformat() if isinstance(deadline, datetime) else str(deadline or ""),
                "notes": d.get("notes", ""),
            }
        )
    return results


def get_upcoming_deadlines(user_id: str, days_ahead: int = 14) -> list[dict[str, Any]]:
    db = get_mongo_db()
    now = datetime.now(timezone.utc)
    cutoff = now + timedelta(days=days_ahead)
    docs = list(
        db["applications"]
        .find(
            {
                "userId": _to_oid(user_id),
                "deadline": {"$gte": now, "$lte": cutoff},
            }
        )
        .sort("deadline", 1)
    )
    return [
        {
            "application_id": str(d["_id"]),
            "company": d.get("company", ""),
            "role": d.get("role", ""),
            "status": d.get("status", ""),
            "matchScore": d.get("matchScore"),
            "deadline": d["deadline"].isoformat(),
        }
        for d in docs
    ]


def get_skill_gaps_and_study_plan(user_id: str, application_id: str | None = None) -> list[dict[str, Any]]:
    db = get_mongo_db()
    app_query: dict[str, Any] = {"userId": _to_oid(user_id)}
    if application_id:
        app_query["_id"] = _to_oid(application_id)

    apps = list(db["applications"].find(app_query).limit(10))
    enriched = []
    for app in apps:
        aid = app["_id"]
        analysis = db["jobanalyses"].find_one({"applicationId": aid}) or {}
        plan = db["studyplans"].find_one({"applicationId": aid}) or {}
        enriched.append(
            {
                "application_id": str(aid),
                "company": app.get("company", ""),
                "role": app.get("role", ""),
                "matchScore": app.get("matchScore"),
                "requiredSkills": analysis.get("requiredSkills", []),
                "preferredSkills": analysis.get("preferredSkills", []),
                "studyPlanOverview": plan.get("overview", ""),
                "studySteps": [
                    {
                        "skill": s.get("skill"),
                        "focus": s.get("focus"),
                        "pendingTasks": [
                            t.get("text") for t in s.get("tasks", []) if not t.get("completed")
                        ],
                    }
                    for s in plan.get("steps", [])
                ],
            }
        )
    return enriched

def get_application_and_resume(user_id: str, application_id: str) -> dict[str, Any]:
    db = get_mongo_db()
    app = db["applications"].find_one(
        {"_id": _to_oid(application_id), "userId": _to_oid(user_id)}
    )
    if not app:
        raise ValueError("Application not found for this user.")

    resume = db["resumes"].find_one({"userId": _to_oid(user_id)}) or {}
    analysis = db["jobanalyses"].find_one({"applicationId": app["_id"]}) or {}

    return {
        "application": {
            "application_id": str(app["_id"]),
            "company": app.get("company", ""),
            "role": app.get("role", ""),
            "jobDescription": app.get("jobDescription", ""),
            "notes": app.get("notes", ""),
            "matchScore": app.get("matchScore"),
        },
        "parsedProfile": resume.get("parsedProfile", {}),
        "jobAnalysis": {
            "requiredSkills": analysis.get("requiredSkills", []),
            "preferredSkills": analysis.get("preferredSkills", []),
            "keywords": analysis.get("keywords", []),
        },
    }


def save_tailored_application_version(
    user_id: str,
    application_id: str,
    tailored_bullets: list[dict[str, Any]],
    cover_letter_paragraph: str,
) -> dict[str, Any]:
    db = get_mongo_db()
    now = datetime.now(timezone.utc)
    payload = {
        "tailoredBullets": tailored_bullets,
        "coverLetterParagraph": cover_letter_paragraph,
        "approvedAt": now,
    }
    res = db["applications"].update_one(
        {"_id": _to_oid(application_id), "userId": _to_oid(user_id)},
        {"$set": {"tailoredVersion": payload, "updatedAt": now}},
    )
    if res.matched_count == 0:
        raise ValueError("Application not found while saving tailored version.")
    return payload


def append_weak_topics_to_study_plan(
    application_id: str,
    company: str,
    role: str,
    weak_topics: list[str],
) -> int:
    """
    Appends weak concepts discovered during a mock interview directly into the
    application's MongoDB StudyPlan document (creating one if it doesn't exist yet).
    """
    cleaned = list(dict.fromkeys(t.strip() for t in weak_topics if t and t.strip()))
    if not cleaned:
        return 0

    db = get_mongo_db()
    app_oid = _to_oid(application_id)
    existing = db["studyplans"].find_one({"applicationId": app_oid})
    current_steps = existing.get("steps", []) if existing else []
    next_order = len(current_steps) + 1

    new_steps = []
    for idx, topic in enumerate(cleaned):
        new_steps.append(
            {
                "order": next_order + idx,
                "skill": topic,
                "focus": "Mock Interview Weak Spot — Targeted Review",
                "tasks": [
                    {
                        "text": f"Review core concepts and trade-offs for {topic} (flagged in {company} {role} mock interview)",
                        "completed": False,
                    },
                    {
                        "text": f"Practice 2 hands-on problems or architecture walkthroughs on {topic}",
                        "completed": False,
                    },
                ],
            }
        )

    now = datetime.now(timezone.utc)
    if existing:
        db["studyplans"].update_one(
            {"_id": existing["_id"]},
            {"$push": {"steps": {"$each": new_steps}}, "$set": {"updatedAt": now}},
        )
    else:
        db["studyplans"].insert_one(
            {
                "applicationId": app_oid,
                "overview": f"Personalized preparation plan for {company} — {role} (includes Adaptive Mock Interview remediation).",
                "steps": new_steps,
                "createdAt": now,
                "updatedAt": now,
            }
        )
    return len(new_steps)