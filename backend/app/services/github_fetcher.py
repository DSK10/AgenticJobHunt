from typing import Any

from github import Github, GithubException

from app.core.config import get_settings


def fetch_github_profile(github_url: str) -> dict[str, Any]:
    """Fetch public GitHub profile data."""
    username = _extract_username(github_url)
    if not username:
        return {"error": "Invalid GitHub URL", "username": None}

    settings = get_settings()
    gh = Github(settings.github_token) if settings.github_token else Github()

    try:
        user = gh.get_user(username)
        repos = []
        languages: dict[str, int] = {}

        for repo in user.get_repos(sort="updated")[:10]:
            if repo.fork:
                continue
            repo_langs = repo.get_languages()
            for lang, count in repo_langs.items():
                try:
                    byte_count = int(count)
                except (TypeError, ValueError):
                    continue
                languages[lang] = languages.get(lang, 0) + byte_count
            repos.append(
                {
                    "name": repo.name,
                    "description": repo.description or "",
                    "stars": repo.stargazers_count,
                    "language": repo.language,
                    "url": repo.html_url,
                }
            )

        return {
            "username": user.login,
            "name": user.name or user.login,
            "bio": user.bio or "",
            "location": user.location or "",
            "public_repos": user.public_repos,
            "followers": user.followers,
            "top_repos": repos,
            "languages": dict(sorted(languages.items(), key=lambda x: x[1], reverse=True)[:8]),
            "profile_url": user.html_url,
        }
    except GithubException as exc:
        return {"error": str(exc), "username": username}


def _extract_username(url: str) -> str | None:
    url = url.strip().rstrip("/")
    if not url:
        return None
    if "github.com" in url:
        parts = url.split("github.com/")[-1].split("/")
        return parts[0] if parts[0] else None
    return url.lstrip("@")
