import base64
import re
from typing import Any
import httpx


def extract_github_username(parsed_profile: dict[str, Any]) -> str | None:
    """Scans parsed resume fields for a github.com/<username> URL."""
    blob = str(parsed_profile)
    match = re.search(r"github\.com/([A-Za-z0-9-]+)", blob)
    if match:
        username = match.group(1)
        if username.lower() not in {"features", "topics", "orgs", "marketplace"}:
            return username
    return None


def inspect_github_repos(username: str, max_repos: int = 5) -> list[dict[str, Any]]:
    """
    Read-only GitHub API inspector that fetches a candidate's public repositories,
    primary languages, star counts, and README excerpts to ground resume tailoring.
    """
    if not username:
        return []

    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "CareerLens-AI-Service",
    }

    try:
        with httpx.Client(timeout=8.0, headers=headers) as client:
            resp = client.get(
                f"https://api.github.com/users/{username}/repos",
                params={"sort": "updated", "per_page": max_repos, "type": "owner"},
            )
            if resp.status_code != 200:
                return []

            repos = resp.json()
            summaries: list[dict[str, Any]] = []

            for repo in repos:
                if repo.get("fork"):
                    continue
                name = repo.get("name", "")
                readme_excerpt = ""

                readme_resp = client.get(
                    f"https://api.github.com/repos/{username}/{name}/readme"
                )
                if readme_resp.status_code == 200:
                    encoded = readme_resp.json().get("content", "")
                    if encoded:
                        decoded = base64.b64decode(encoded).decode(
                            "utf-8", errors="ignore"
                        )
                        # Keep clean first 600 chars of README
                        clean_lines = [
                            ln.strip()
                            for ln in decoded.splitlines()
                            if ln.strip() and not ln.strip().startswith("![")
                        ]
                        readme_excerpt = " ".join(clean_lines)[:600]

                summaries.append(
                    {
                        "repo": name,
                        "url": repo.get("html_url", ""),
                        "description": repo.get("description") or "",
                        "language": repo.get("language") or "Multiple",
                        "stars": repo.get("stargazers_count", 0),
                        "topics": repo.get("topics", []),
                        "readme_excerpt": readme_excerpt,
                    }
                )

            return summaries
    except Exception:
        return []