from __future__ import annotations

from django.utils import timezone

from apps.integrations.models import GitHubAccount
from apps.milestones.models import MilestoneStatus
from apps.projects.models import ApplicationStatus, Project

from .models import BuilderContribution

GITHUB_PROOF_CAVEAT = (
    "Repository control was proven by a signed file committed to the repository. "
    "This proves commit control with a linked wallet, not GitHub account ownership "
    "or project ownership."
)


def _github_payload(account: GitHubAccount) -> dict:
    return {
        "repo_url": account.repo_url,
        "repo_owner": account.repo_owner,
        "repo_name": account.repo_name,
        "github_login": account.github_login,
        "proof_method": account.proof_method,
        "verified_at": account.verified_at,
        "caveat": GITHUB_PROOF_CAVEAT,
    }


def _project_github(project) -> dict | None:
    try:
        account = project.github_account
    except GitHubAccount.DoesNotExist:
        return None
    return _github_payload(account)


def builder_passport(user) -> dict:
    """Public history derived only from verified milestone records. No score."""
    contributions = (
        BuilderContribution.objects.filter(
            builder=user,
            project__application_status=ApplicationStatus.APPROVED,
            milestone__status=MilestoneStatus.VERIFIED,
            milestone__required_approvals__gte=2,
        )
        .select_related("project", "project__github_account", "milestone")
        .prefetch_related("milestone__reviews")
        .order_by("-verified_at")
    )
    entries = []
    project_ids = set()
    for contribution in contributions:
        milestone = contribution.milestone
        project_ids.add(contribution.project_id)
        reviews = list(milestone.reviews.all())
        entries.append(
            {
                "project": {
                    "id": contribution.project_id,
                    "name": contribution.project.name,
                    "slug": contribution.project.slug,
                },
                "role": contribution.role,
                "milestone": {
                    "id": milestone.id,
                    "title": milestone.title,
                    "round": milestone.current_round,
                    "verified_at": contribution.verified_at,
                    "chain": {
                        "pda": milestone.onchain_milestone_pda,
                        "signature": contribution.chain_signature
                        or milestone.chain_signature,
                        "slot": contribution.chain_slot
                        if contribution.chain_slot is not None
                        else milestone.chain_slot,
                    },
                },
                "reviews": [
                    {
                        "decision": review.decision,
                        "reviewer_wallet": review.reviewer.wallet_address,
                        "created_at": review.created_at,
                        "chain_signature": review.chain_signature,
                    }
                    for review in reviews
                ],
                "github": _project_github(contribution.project),
            }
        )

    projects = list(
        Project.objects.filter(
            founder=user,
            application_status=ApplicationStatus.APPROVED,
            github_account__isnull=False,
        )
        .select_related("github_account")
        .order_by("name")
    )
    github_repos: list[dict] = []
    seen_repos: set[str] = set()
    for project in projects:
        account = project.github_account
        if account.repo_url in seen_repos:
            continue
        seen_repos.add(account.repo_url)
        github_repos.append(
            {
                "project": {
                    "id": project.id,
                    "name": project.name,
                    "slug": project.slug,
                },
                **_github_payload(account),
            }
        )

    return {
        "builder": {
            "id": user.id,
            "display_name": user.display_name or "Unnamed builder",
        },
        "verified_milestones": len(entries),
        "projects_with_verified_milestones": len(project_ids),
        "proven_repositories": len(github_repos),
        "github_repos": github_repos,
        "entries": entries,
        "generated_at": timezone.now(),
        "notice": (
            "Derived only from verified milestones with at least two approvals. "
            "No score, rating or prediction is calculated."
        ),
        "github_caveat": GITHUB_PROOF_CAVEAT,
    }
