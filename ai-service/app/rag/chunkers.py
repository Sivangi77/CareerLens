from typing import Any


def _stringify_item(item: Any) -> str:
    if isinstance(item, str):
        return item.strip()
    if isinstance(item, dict):
        parts = []
        for k, v in item.items():
            if v is None or v == "" or v == []:
                continue
            if isinstance(v, list):
                parts.append(f"{k}: {', '.join(str(x) for x in v)}")
            else:
                parts.append(f"{k}: {v}")
        return " | ".join(parts)
    return str(item).strip()


def chunk_resume_profile(parsed_profile: dict[str, Any], file_name: str = "Resume") -> list[dict]:
    """
    Converts CareerLens Mongoose `Resume.parsedProfile` into semantic, citation-tagged chunks.
    """
    chunks: list[dict] = []

    summary = (parsed_profile.get("summary") or "").strip()
    if summary:
        chunks.append(
            {
                "text": f"Professional Summary: {summary}",
                "citation": "[Resume: Summary]",
                "metadata": {"section": "summary", "file_name": file_name},
            }
        )

    skills = parsed_profile.get("skills") or []
    if skills:
        chunks.append(
            {
                "text": f"Technical & Core Skills: {', '.join(str(s) for s in skills)}",
                "citation": "[Resume: Skills]",
                "metadata": {"section": "skills", "file_name": file_name},
            }
        )

    for idx, exp in enumerate(parsed_profile.get("experience") or [], start=1):
        text = _stringify_item(exp)
        if not text:
            continue
        label = exp.get("role") or exp.get("title") or exp.get("company") if isinstance(exp, dict) else f"Experience {idx}"
        chunks.append(
            {
                "text": f"Work / Leadership Experience ({label}): {text}",
                "citation": f"[Resume: Experience {idx} — {label}]",
                "metadata": {"section": "experience", "index": idx},
            }
        )

    for idx, proj in enumerate(parsed_profile.get("projects") or [], start=1):
        text = _stringify_item(proj)
        if not text:
            continue
        label = proj.get("name") or proj.get("title") if isinstance(proj, dict) else f"Project {idx}"
        chunks.append(
            {
                "text": f"Project ({label}): {text}",
                "citation": f"[Resume: Project {idx} — {label}]",
                "metadata": {"section": "projects", "index": idx},
            }
        )

    education = parsed_profile.get("education") or []
    if education:
        edu_text = "\n".join(_stringify_item(e) for e in education if _stringify_item(e))
        if edu_text:
            chunks.append(
                {
                    "text": f"Education:\n{edu_text}",
                    "citation": "[Resume: Education]",
                    "metadata": {"section": "education"},
                }
            )

    certs = parsed_profile.get("certifications") or []
    if certs:
        chunks.append(
            {
                "text": f"Certifications & Achievements: {', '.join(str(c) for c in certs)}",
                "citation": "[Resume: Certifications]",
                "metadata": {"section": "certifications"},
            }
        )

    return chunks


def chunk_job_description(
    application_id: str,
    company: str,
    role: str,
    job_description: str,
    notes: str = "",
    chunk_size: int = 900,
    overlap: int = 150,
) -> list[dict]:
    """
    Splits a job description + user notes into overlapping chunks with [JD: Company — Role] citations.
    """
    full_text = (job_description or "").strip()
    if notes and notes.strip():
        full_text = f"{full_text}\n\nCandidate Application Notes: {notes.strip()}".strip()

    if not full_text:
        return []

    citation = f"[JD: {company} — {role}]"
    chunks: list[dict] = []
    start = 0
    part = 1
    while start < len(full_text):
        end = start + chunk_size
        piece = full_text[start:end].strip()
        if piece:
            chunks.append(
                {
                    "text": f"Company: {company} | Role: {role}\n{piece}",
                    "citation": f"{citation} (Part {part})" if len(full_text) > chunk_size else citation,
                    "metadata": {
                        "application_id": application_id,
                        "company": company,
                        "role": role,
                    },
                }
            )
            part += 1
        start += chunk_size - overlap

    return chunks