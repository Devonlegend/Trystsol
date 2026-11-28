"""Deterministic GitHub evidence checks.

Every check is an objective observation about a GitHub resource. Existence of a
commit, pull request, release or workflow run does not prove that a milestone's
acceptance criteria were met.
"""

from __future__ import annotations

import datetime as dt
import re
from dataclasses import dataclass
from urllib.parse import urlparse

from django.utils import timezone

from apps.integrations import github

from ..models import ValidatorKind
from .base import ValidationResult, errored, failed, passed, skipped

OWNER_REPO_RE = re.compile(r"^[A-Za-z0-9_.-]{1,100}$")

EXPECTED_KIND = {
    "github_repository": "repo",
    "github_commit": "commit",
    "pull_request": "pull",
    "github_release": "release",
    "github_actions": "actions",
}


@dataclass(frozen=True)
class GithubRef:
    kind: str
    owner: str
    repo: str
    ref: str | None
    canonical: str


def _github_parts(url: str) -> list[str]:
    parsed = urlparse((url or "").strip())
    if parsed.scheme not in ("http", "https"):
        raise github.GitHubError("Evidence URI must be http(s).")
    if parsed.netloc.lower() not in ("github.com", "www.github.com"):
        raise github.GitHubError("Evidence URI must be a github.com URL.")
    return [part for part in parsed.path.split("/") if part]


def parse_github_ref(url: str) -> GithubRef:
    parts = _github_parts(url)
    if len(parts) < 2:
        raise github.GitHubError("GitHub URI is missing owner or repository.")
    owner, repo = parts[0], parts[1]
    if repo.endswith(".git"):
        repo = repo[:-4]
    if not OWNER_REPO_RE.match(owner) or not OWNER_REPO_RE.match(repo):
        raise github.GitHubError("Invalid GitHub owner or repository.")
    rest = parts[2:]
    canonical = f"https://github.com/{owner}/{repo}"
    if not rest:
        return GithubRef("repo", owner, repo, None, canonical)
    head = rest[0]
    if head == "commit" and len(rest) >= 2:
        sha = rest[1]
        return GithubRef("commit", owner, repo, sha, f"{canonical}/commit/{sha}")
    if head in ("pull", "pulls") and len(rest) >= 2:
        number = rest[1]
        if not number.isdigit():
            raise github.GitHubError("Pull request number is not numeric.")
        return GithubRef("pull", owner, repo, number, f"{canonical}/pull/{number}")
    if head == "releases" and len(rest) >= 2:
        if rest[1] == "tag" and len(rest) >= 3:
            tag = "/".join(rest[2:])
            return GithubRef("release", owner, repo, tag, f"{canonical}/releases/tag/{tag}")
        if rest[1] == "latest":
            return GithubRef("release", owner, repo, None, f"{canonical}/releases/latest")
    if head == "actions" and len(rest) >= 3 and rest[1] == "runs":
        run_id = rest[2]
        if not run_id.isdigit():
            raise github.GitHubError("Actions run id is not numeric.")
        return GithubRef("actions", owner, repo, run_id, f"{canonical}/actions/runs/{run_id}")
    raise github.GitHubError("Unsupported GitHub evidence URL.")


def _submitted_at(evidence) -> dt.datetime | None:
    submission = getattr(evidence, "submission", None)
    return getattr(submission, "submitted_at", None) if submission else None


def _parse_iso(value: str | None) -> dt.datetime | None:
    if not value:
        return None
    try:
        parsed = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=dt.timezone.utc)
    return parsed


def validate(evidence) -> ValidationResult:
    checks = []
    fetched_at = timezone.now()
    try:
        ref = parse_github_ref(evidence.uri)
    except github.GitHubError as exc:
        return ValidationResult(
            validator=ValidatorKind.GITHUB,
            checks=[failed("url", "GitHub URL is valid", str(exc))],
            summary="The evidence URI is not a supported GitHub URL.",
            source="GitHub URL parser",
            source_url="",
            fetched_at=fetched_at,
        )

    expected = EXPECTED_KIND.get(evidence.evidence_type)
    if expected and expected != ref.kind:
        return ValidationResult(
            validator=ValidatorKind.GITHUB,
            checks=[
                failed(
                    "url_type",
                    "URL matches the declared evidence type",
                    f"Declared {evidence.evidence_type}, URL is a {ref.kind}.",
                )
            ],
            summary="The GitHub URL does not match the declared evidence type.",
            source="GitHub URL parser",
            source_url=ref.canonical,
            fetched_at=fetched_at,
        )

    raw: dict = {}
    try:
        if ref.kind == "repo":
            data = github.fetch_repo(ref.owner, ref.repo)
            raw = data
            checks = [
                passed("exists", "Repository exists", data.get("full_name") or ""),
                passed(
                    "default_branch",
                    "Default branch is readable",
                    data.get("default_branch") or "unknown",
                ),
                passed(
                    "visibility",
                    "Repository visibility",
                    data.get("visibility") or "unknown",
                ),
                passed(
                    "archived",
                    "Archived status",
                    "archived" if data.get("archived") else "not archived",
                ),
            ]
            summary = (
                "The repository exists. Repository metadata is not proof of the "
                "milestone's acceptance criteria."
            )
        elif ref.kind == "commit":
            data = github.fetch_commit(ref.owner, ref.repo, ref.ref or "")
            raw = data
            checks = [
                passed("exists", "Commit exists", data.get("sha") or ref.ref or ""),
                passed("message", "Commit message", data.get("message") or ""),
                passed(
                    "committed_at", "Commit timestamp", str(data.get("committed_at") or "")
                ),
            ]
            submitted = _submitted_at(evidence)
            committed = _parse_iso(data.get("committed_at"))
            if submitted and committed:
                if committed > submitted + dt.timedelta(minutes=5):
                    checks.append(
                        failed(
                            "before_submission",
                            "Commit predates the submission",
                            f"Commit {committed.isoformat()} is after submission "
                            f"{submitted.isoformat()}.",
                        )
                    )
                else:
                    checks.append(
                        passed("before_submission", "Commit predates the submission")
                    )
            else:
                checks.append(
                    skipped(
                        "before_submission",
                        "Commit predates the submission",
                        "Timestamp or submission time unavailable.",
                    )
                )
            summary = "The commit exists. A commit does not prove the milestone criteria."
        elif ref.kind == "pull":
            data = github.fetch_pull_request(ref.owner, ref.repo, int(ref.ref or 0))
            raw = data
            checks = [
                passed("exists", "Pull request exists", f"#{data.get('number')}"),
                passed("state", "Pull request state", data.get("state") or ""),
                passed(
                    "merged",
                    "Merge status",
                    "merged" if data.get("merged") else "not merged",
                ),
                passed("title", "Pull request title", data.get("title") or ""),
            ]
            if data.get("draft"):
                checks.append(failed("draft", "Pull request is ready", "Draft PR."))
            else:
                checks.append(passed("draft", "Pull request is ready"))
            summary = "The pull request exists. Merge state is recorded, not judged."
        elif ref.kind == "release":
            data = github.fetch_release(ref.owner, ref.repo, ref.ref)
            raw = data
            checks = [
                passed("exists", "Release exists", data.get("tag_name") or ""),
                passed(
                    "published",
                    "Release is published",
                    (
                        "draft"
                        if data.get("draft")
                        else ("prerelease" if data.get("prerelease") else "published")
                    ),
                ),
                passed(
                    "published_at", "Release timestamp", str(data.get("published_at") or "")
                ),
            ]
            if data.get("draft"):
                checks[1] = failed("published", "Release is published", "Draft release.")
            summary = "The release exists. A release does not prove the milestone criteria."
        else:  # actions
            data = github.fetch_workflow_run(ref.owner, ref.repo, int(ref.ref or 0))
            raw = data
            conclusion = data.get("conclusion")
            checks = [
                passed("exists", "Workflow run exists", str(data.get("id") or ref.ref)),
                passed("status", "Workflow status", data.get("status") or ""),
                (
                    passed("conclusion", "Workflow conclusion", conclusion or "")
                    if conclusion == "success"
                    else failed(
                        "conclusion",
                        "Workflow conclusion",
                        conclusion or "not successful",
                    )
                ),
                passed("head_sha", "Workflow commit", data.get("head_sha") or ""),
            ]
            summary = "The workflow run exists and its conclusion is recorded."
    except github.GitHubNotFound:
        return ValidationResult(
            validator=ValidatorKind.GITHUB,
            checks=[failed("exists", "GitHub resource exists", "GitHub returned 404.")],
            summary="The linked GitHub resource was not found.",
            source="GitHub REST API",
            source_url=ref.canonical,
            fetched_at=fetched_at,
        )
    except github.GitHubError as exc:
        return ValidationResult(
            validator=ValidatorKind.GITHUB,
            checks=[errored("github", "GitHub request", str(exc))],
            summary="GitHub could not be checked.",
            source="GitHub REST API",
            source_url=ref.canonical,
            fetched_at=fetched_at,
        )

    return ValidationResult(
        validator=ValidatorKind.GITHUB,
        checks=checks,
        summary=summary,
        source="GitHub REST API",
        source_url=ref.canonical,
        fetched_at=fetched_at,
        raw=raw,
    )
