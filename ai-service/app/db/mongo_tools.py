from datetime import datetime, timezone, timedelta
from functools import lru_cache
from typing import Any
from bson import ObjectId
from pymongo import MongoClient
from app.core.config import settings


@lru_cache(maxsize=1)
def get_mongo_db():
    client = MongoClient(settings.MONGODB_URI)
    return client.get_default_database(default="careerlens")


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