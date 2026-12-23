from __future__ import annotations

import logging
import uuid

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from apps.chain import pdas
from apps.chain.services import prepare_intent
from apps.common.models import AuditLog
from apps.milestones.models import Milestone, MilestoneStatus
from apps.projects.models import ApplicationStatus, Project
from apps.reviews.models import Reviewer, ReviewerAssignment

from .models import Campaign, CampaignStatus, CampaignTranche, Contribution

logger = logging.getLogger(__name__)

SYSTEM_PROGRAM = "11111111111111111111111111111111"
MAX_TRANCHES = 5


class FundingError(Exception):
    def __init__(self, message: str, code: str = "funding_invalid", http_status: int = 400):
        super().__init__(message)
        self.code = code
        self.http_status = http_status


def _wallet_for(user) -> str | None:
    if user is None or not getattr(user, "is_authenticated", False):
        return None
    wallet = user.wallets.filter(is_primary=True).first() or user.wallets.first()
    return wallet.address if wallet else None


def _require_sandbox() -> None:
    """Milestone-gated funding is Devnet-only in this sandbox (ADR-0025)."""
    if not getattr(settings, "FUNDING_ENABLED", True):
        raise FundingError(
            "The milestone-gated funding sandbox is disabled.",
            "funding_disabled",
            http_status=503,
        )
    cluster = getattr(settings, "LAUNCH_CLUSTER", "devnet")
    if cluster != "devnet":
        raise FundingError(
            "Milestone-gated funding is only available on Devnet.",
            "devnet_only",
            http_status=400,
        )


def _fee_recipient() -> str:
    recipient = (getattr(settings, "FUNDING_FEE_RECIPIENT", "") or "").strip()
    if not recipient:
        raise FundingError(
            "Funding fee recipient is not configured.",
            "fee_recipient_missing",
            http_status=503,
        )
    return recipient


def campaign_summary(campaign: Campaign, user=None) -> dict:
    tranches = list(
        campaign.tranches.select_related("milestone").order_by("order", "created_at")
    )
    contributions = campaign.contributions.all()
    contribution_count = contributions.count()
    my_contribution = None
    wallet = _wallet_for(user)
    if wallet:
        item = contributions.filter(contributor_wallet=wallet).first()
        if item:
            my_contribution = {
                "id": item.id,
                "amount_lamports": item.amount_lamports,
                "voted_refund": item.voted_refund,
                "claimed": item.claimed,
                "refunded_at": item.refunded_at,
                "refund_lamports": item.refund_lamports,
                "chain_signature": item.chain_signature,
                "refund_signature": item.refund_signature,
            }
    launch = campaign.launch
    return {
        "id": campaign.id,
        "project": {
            "id": campaign.project_id,
            "name": campaign.project.name,
            "slug": campaign.project.slug,
        },
        "title": campaign.title,
        "description": campaign.description,
        "status": campaign.status,
        "data_origin": campaign.data_origin,
        "goal_lamports": campaign.goal_lamports,
        "total_raised": campaign.total_raised,
        "total_released": campaign.total_released,
        "total_fees": campaign.total_fees,
        "refund_votes": campaign.refund_votes,
        "refund_pool": campaign.refund_pool,
        "fee_bps": campaign.fee_bps,
        "fee_recipient": campaign.fee_recipient,
        "deadline": campaign.deadline,
        "founder_wallet": campaign.founder_wallet,
        "campaign_pda": campaign.campaign_pda,
        "vault_pda": campaign.vault_pda,
        "chain_signature": campaign.chain_signature,
        "chain_slot": campaign.chain_slot,
        "contribution_count": contribution_count,
        "my_contribution": my_contribution,
        "launch": (
            {
                "id": launch.id,
                "name": launch.name,
                "symbol": launch.symbol,
                "base_mint": launch.base_mint,
                "pool_address": launch.pool_address,
                "status": launch.status,
            }
            if launch is not None
            else None
        ),
        "tranches": [
            {
                "id": tranche.id,
                "order": tranche.order,
                "milestone": {
                    "id": tranche.milestone_id,
                    "title": tranche.milestone.title,
                    "status": tranche.milestone.status,
                    "chain_pda": tranche.milestone.onchain_milestone_pda,
                    "required_approvals": tranche.milestone.required_approvals,
                },
                "amount_lamports": tranche.amount_lamports,
                "released": tranche.released,
                "released_at": tranche.released_at,
                "release_approvals": tranche.release_approvals,
                "released_amount": tranche.released_amount,
                "fee_amount": tranche.fee_amount,
                "chain_signature": tranche.chain_signature,
            }
            for tranche in tranches
        ],
        "created_at": campaign.created_at,
        "updated_at": campaign.updated_at,
    }


@transaction.atomic
def create_campaign(project: Project, user, data: dict) -> tuple[Campaign, object]:
    _require_sandbox()
    if project.founder_id != user.id:
        raise FundingError(
            "Only the project founder can create a campaign.", "forbidden", http_status=403
        )
    if project.application_status != ApplicationStatus.APPROVED:
        raise FundingError("Project is not approved.", "project_not_approved")
    if not project.onchain_project_pda:
        raise FundingError(
            "Project is not registered on-chain yet.", "project_not_registered"
        )
    wallet = _wallet_for(user)
    if not wallet:
        raise FundingError("Founder has no linked wallet.", "wallet_missing")
    if project.chain_authority != wallet:
        raise FundingError(
            "The founder must accept project authority on-chain before creating a campaign.",
            "authority_not_accepted",
        )
    fee_recipient = _fee_recipient()

    launch = None
    launch_id = data.get("launch_id")
    if launch_id:
        from apps.launch.models import Launch, LaunchStatus

        launch = Launch.objects.filter(
            pk=launch_id, project=project, status=LaunchStatus.CONFIRMED
        ).first()
        if launch is None:
            raise FundingError(
                "Linked launch must be a confirmed Devnet launch for this project.",
                "launch_invalid",
            )

    goal = int(data["goal_lamports"])
    deadline = data["deadline"]
    if deadline <= timezone.now():
        raise FundingError("The campaign deadline must be in the future.", "deadline_invalid")
    tranche_inputs = data["tranches"]
    if not 1 <= len(tranche_inputs) <= MAX_TRANCHES:
        raise FundingError(
            f"Campaigns need between 1 and {MAX_TRANCHES} milestone tranches.",
            "tranches_invalid",
        )
    milestone_ids = [item["milestone_id"] for item in tranche_inputs]
    if len(set(milestone_ids)) != len(milestone_ids):
        raise FundingError("A milestone can only appear once.", "tranches_invalid")
    milestones = {
        item.id: item
        for item in Milestone.objects.filter(project=project, id__in=milestone_ids)
    }
    if len(milestones) != len(milestone_ids):
        raise FundingError(
            "Every tranche must reference a milestone belonging to this project.",
            "tranches_invalid",
        )
    total = 0
    ordered: list[tuple[Milestone, int]] = []
    for item in tranche_inputs:
        milestone = milestones[item["milestone_id"]]
        if not milestone.onchain_milestone_pda:
            raise FundingError(
                "Every tranche milestone must be registered on-chain first.",
                "milestone_not_registered",
            )
        amount = int(item["amount_lamports"])
        if amount <= 0:
            raise FundingError("Tranche amounts must be positive.", "tranches_invalid")
        total += amount
        ordered.append((milestone, amount))
    if total != goal:
        raise FundingError(
            "Tranche amounts must add up to the campaign goal.", "goal_mismatch"
        )

    campaign_id = uuid.uuid4()
    campaign_address = pdas.campaign_pda(campaign_id)
    campaign = Campaign.objects.create(
        id=campaign_id,
        project=project,
        created_by=user,
        founder_wallet=wallet,
        fee_recipient=fee_recipient,
        fee_bps=getattr(settings, "FUNDING_FEE_BPS", 200),
        launch=launch,
        title=data["title"],
        description=data.get("description", ""),
        goal_lamports=goal,
        deadline=deadline,
        status=CampaignStatus.DRAFT,
        campaign_pda=campaign_address,
        vault_pda=pdas.vault_pda(campaign_address),
    )
    tranches = [
        CampaignTranche.objects.create(
            campaign=campaign,
            milestone=milestone,
            amount_lamports=amount,
            order=index,
        )
        for index, (milestone, amount) in enumerate(ordered)
    ]
    intent = prepare_intent(
        intent="funding.create",
        object_type="campaign",
        object_id=campaign.id,
        payload={
            "instruction": "create_campaign",
            "program_id": settings.PROGRAM_ID,
            "signer": wallet,
            "account": campaign.campaign_pda,
            "args": {
                "campaign_id_hex": campaign.id.hex,
                "goal_lamports": goal,
                "deadline": int(deadline.timestamp()),
                "tranches": [
                    {
                        "milestone": tranche.milestone.onchain_milestone_pda,
                        "amount": tranche.amount_lamports,
                    }
                    for tranche in tranches
                ],
            },
            "accounts": {
                "authority": wallet,
                "project": project.onchain_project_pda,
                "registry": pdas.registry_pda(),
                "campaign": campaign.campaign_pda,
                "system_program": SYSTEM_PROGRAM,
                "milestones": [tranche.milestone.onchain_milestone_pda for tranche in tranches],
            },
            "internal": {"campaign_id": str(campaign.id)},
        },
    )
    AuditLog.objects.create(
        actor=user,
        action="funding.campaign_created",
        object_type="campaign",
        object_id=str(campaign.id),
        metadata={
            "goal_lamports": goal,
            "tranches": len(tranches),
            "launch_id": str(launch.id) if launch else None,
        },
    )
    return campaign, intent


@transaction.atomic
def prepare_contribution(campaign: Campaign, user, *, amount_lamports: int):
    _require_sandbox()
    campaign = (
        Campaign.objects.select_for_update()
        .select_related("project")
        .get(pk=campaign.pk)
    )
    if campaign.status != CampaignStatus.ACTIVE:
        raise FundingError("Campaign is not open for contributions.", "invalid_state")
    if timezone.now() > campaign.deadline:
        raise FundingError("The contribution window has closed.", "deadline_passed")
    amount = int(amount_lamports)
    if amount <= 0:
        raise FundingError("Contribution must be positive.", "amount_invalid")
    if campaign.total_raised == 0 and amount < 1_000_000:
        raise FundingError(
            "The first contribution must be at least 0.001 SOL to cover the vault rent reserve.",
            "amount_too_small",
        )
    if campaign.total_raised + amount > campaign.goal_lamports:
        raise FundingError(
            "This contribution would exceed the campaign goal.", "goal_exceeded"
        )
    wallet = _wallet_for(user)
    if not wallet:
        raise FundingError("Connect a wallet before contributing.", "wallet_missing")
    if not campaign.campaign_pda or not campaign.vault_pda:
        raise FundingError("Campaign is not registered on-chain.", "campaign_not_registered")
    contribution_address = pdas.contribution_pda(campaign.campaign_pda, wallet)
    intent = prepare_intent(
        intent="funding.contribute",
        object_type="campaign",
        object_id=campaign.id,
        payload={
            "instruction": "contribute",
            "program_id": settings.PROGRAM_ID,
            "signer": wallet,
            "account": campaign.campaign_pda,
            "args": {"campaign_id_hex": campaign.id.hex, "amount": amount},
            "accounts": {
                "contributor": wallet,
                "campaign": campaign.campaign_pda,
                "contribution": contribution_address,
                "vault": campaign.vault_pda,
                "system_program": SYSTEM_PROGRAM,
            },
            "internal": {
                "contribution_pda": contribution_address,
                "user_id": str(user.id),
            },
        },
    )
    AuditLog.objects.create(
        actor=user,
        action="funding.contribution_prepared",
        object_type="campaign",
        object_id=str(campaign.id),
        metadata={"amount_lamports": amount, "wallet": wallet},
    )
    return intent


def _require_manager(campaign: Campaign, user) -> None:
    if user.is_admin or campaign.project.founder_id == user.id:
        return
    raise FundingError(
        "Only the project founder or an admin can do this.", "forbidden", http_status=403
    )


def _campaign_tranche(campaign: Campaign, tranche_index: int) -> CampaignTranche:
    tranches = list(
        campaign.tranches.select_related("milestone").order_by("order", "created_at")
    )
    if tranche_index < 0 or tranche_index >= len(tranches):
        raise FundingError("Unknown tranche.", "tranche_invalid")
    return tranches[tranche_index]


@transaction.atomic
def prepare_approve_release(campaign: Campaign, tranche_index: int, user):
    """A reviewer assigned to the tranche milestone approves release on-chain."""
    _require_sandbox()
    campaign = (
        Campaign.objects.select_for_update()
        .select_related("project")
        .get(pk=campaign.pk)
    )
    if campaign.status != CampaignStatus.ACTIVE:
        raise FundingError("Campaign is not active.", "invalid_state")
    tranche = _campaign_tranche(campaign, tranche_index)
    if tranche.released:
        raise FundingError("This tranche has already been released.", "tranche_released")
    milestone = tranche.milestone
    if milestone.status != MilestoneStatus.VERIFIED:
        raise FundingError(
            "The linked milestone must be Verified before reviewers approve release.",
            "milestone_not_verified",
        )
    if not milestone.onchain_milestone_pda:
        raise FundingError("Milestone is not registered on-chain.", "milestone_not_registered")
    if tranche.release_approvals >= milestone.required_approvals:
        raise FundingError(
            "This tranche already has enough reviewer release approvals.",
            "release_already_approved",
        )
    reviewer = Reviewer.objects.filter(user=user, active=True).first()
    if reviewer is None:
        raise FundingError("Active reviewer profile required.", "forbidden", http_status=403)
    if not ReviewerAssignment.objects.filter(
        milestone=milestone, reviewer=reviewer, revoked_at__isnull=True
    ).exists():
        raise FundingError(
            "Reviewer is not assigned to this milestone.", "not_assigned", http_status=403
        )
    wallet = _wallet_for(user)
    if not wallet or wallet != reviewer.wallet_address:
        raise FundingError("Connected wallet does not match reviewer wallet.", "wallet_mismatch")
    approval_address = pdas.release_approval_pda(
        campaign.campaign_pda, milestone.onchain_milestone_pda, wallet
    )
    intent = prepare_intent(
        intent="funding.approve_release",
        object_type="campaign",
        object_id=campaign.id,
        payload={
            "instruction": "approve_release",
            "program_id": settings.PROGRAM_ID,
            "signer": wallet,
            "account": campaign.campaign_pda,
            "args": {
                "campaign_id_hex": campaign.id.hex,
                "tranche_index": tranche_index,
            },
            "accounts": {
                "reviewer_wallet": wallet,
                "registry": pdas.registry_pda(),
                "reviewer": pdas.reviewer_pda(wallet),
                "campaign": campaign.campaign_pda,
                "milestone": milestone.onchain_milestone_pda,
                "release_approval": approval_address,
                "system_program": SYSTEM_PROGRAM,
            },
            "internal": {
                "tranche_id": str(tranche.id),
                "reviewer_id": str(reviewer.id),
            },
        },
    )
    AuditLog.objects.create(
        actor=user,
        action="funding.release_approval_prepared",
        object_type="campaign",
        object_id=str(campaign.id),
        metadata={"tranche_id": str(tranche.id), "reviewer_wallet": wallet},
    )
    return intent


@transaction.atomic
def prepare_release(campaign: Campaign, tranche_index: int, user):
    _require_sandbox()
    campaign = (
        Campaign.objects.select_for_update()
        .select_related("project")
        .get(pk=campaign.pk)
    )
    _require_manager(campaign, user)
    if campaign.status != CampaignStatus.ACTIVE:
        raise FundingError("Campaign is not active.", "invalid_state")
    tranche = _campaign_tranche(campaign, tranche_index)
    if tranche.released:
        raise FundingError("This tranche has already been released.", "tranche_released")
    if tranche.milestone.status != MilestoneStatus.VERIFIED:
        raise FundingError(
            "The linked milestone must be Verified before this tranche can be released.",
            "milestone_not_verified",
        )
    if tranche.release_approvals < tranche.milestone.required_approvals:
        raise FundingError(
            "Reviewers have not yet approved this release.",
            "release_not_approved",
        )
    if not tranche.milestone.onchain_milestone_pda:
        raise FundingError("Milestone is not registered on-chain.", "milestone_not_registered")
    wallet = _wallet_for(user)
    if not wallet:
        raise FundingError("Wallet is missing.", "wallet_missing")
    fee_recipient = campaign.fee_recipient or _fee_recipient()
    intent = prepare_intent(
        intent="funding.release",
        object_type="campaign",
        object_id=campaign.id,
        payload={
            "instruction": "release_tranche",
            "program_id": settings.PROGRAM_ID,
            "signer": wallet,
            "account": campaign.campaign_pda,
            "args": {
                "campaign_id_hex": campaign.id.hex,
                "tranche_index": tranche_index,
            },
            "accounts": {
                "caller": wallet,
                "campaign": campaign.campaign_pda,
                "milestone": tranche.milestone.onchain_milestone_pda,
                "founder": campaign.founder_wallet,
                "fee_recipient": fee_recipient,
                "vault": campaign.vault_pda,
                "system_program": SYSTEM_PROGRAM,
            },
            "internal": {"tranche_id": str(tranche.id), "tranche_index": tranche_index},
        },
    )
    return intent


@transaction.atomic
def prepare_vote_refund(campaign: Campaign, tranche_index: int, user):
    _require_sandbox()
    campaign = Campaign.objects.select_for_update().get(pk=campaign.pk)
    if campaign.status != CampaignStatus.ACTIVE:
        raise FundingError("Campaign is not active.", "invalid_state")
    tranche = _campaign_tranche(campaign, tranche_index)
    if tranche.released:
        raise FundingError("This tranche has already been released.", "tranche_released")
    if tranche.milestone.status != MilestoneStatus.REJECTED:
        raise FundingError(
            "Refund votes are only available while the milestone is Rejected.",
            "milestone_not_rejected",
        )
    if not tranche.milestone.onchain_milestone_pda:
        raise FundingError("Milestone is not registered on-chain.", "milestone_not_registered")
    wallet = _wallet_for(user)
    if not wallet:
        raise FundingError("Wallet is missing.", "wallet_missing")
    contribution = Contribution.objects.filter(
        campaign=campaign, contributor_wallet=wallet
    ).first()
    if contribution is None:
        raise FundingError("Only supporters of this campaign can vote.", "contribution_missing")
    if contribution.claimed:
        raise FundingError("This contribution has already been refunded.", "already_refunded")
    if contribution.voted_refund:
        raise FundingError("You have already voted for a refund.", "already_voted")
    intent = prepare_intent(
        intent="funding.vote_refund",
        object_type="campaign",
        object_id=campaign.id,
        payload={
            "instruction": "vote_refund",
            "program_id": settings.PROGRAM_ID,
            "signer": wallet,
            "account": campaign.campaign_pda,
            "args": {
                "campaign_id_hex": campaign.id.hex,
                "tranche_index": tranche_index,
            },
            "accounts": {
                "contributor": wallet,
                "campaign": campaign.campaign_pda,
                "milestone": tranche.milestone.onchain_milestone_pda,
                "contribution": contribution.contribution_pda
                or pdas.contribution_pda(campaign.campaign_pda, wallet),
            },
            "internal": {
                "contribution_id": str(contribution.id),
                "tranche_id": str(tranche.id),
            },
        },
    )
    return intent


@transaction.atomic
def prepare_admin_open_refunds(campaign: Campaign, tranche_index: int, user):
    _require_sandbox()
    campaign = (
        Campaign.objects.select_for_update()
        .select_related("project")
        .get(pk=campaign.pk)
    )
    if not user.is_admin:
        raise FundingError("Administrator role required.", "forbidden", http_status=403)
    if campaign.status != CampaignStatus.ACTIVE:
        raise FundingError("Campaign is not active.", "invalid_state")
    tranche = _campaign_tranche(campaign, tranche_index)
    if tranche.released:
        raise FundingError("This tranche has already been released.", "tranche_released")
    if tranche.milestone.status != MilestoneStatus.REJECTED:
        raise FundingError("The milestone is not Rejected.", "milestone_not_rejected")
    if not tranche.milestone.onchain_milestone_pda:
        raise FundingError("Milestone is not registered on-chain.", "milestone_not_registered")
    wallet = _wallet_for(user)
    if not wallet:
        raise FundingError("Admin has no linked wallet.", "wallet_missing")
    intent = prepare_intent(
        intent="funding.admin_open_refunds",
        object_type="campaign",
        object_id=campaign.id,
        payload={
            "instruction": "admin_open_refunds",
            "program_id": settings.PROGRAM_ID,
            "signer": wallet,
            "account": campaign.campaign_pda,
            "args": {
                "campaign_id_hex": campaign.id.hex,
                "tranche_index": tranche_index,
            },
            "accounts": {
                "admin": wallet,
                "registry": pdas.registry_pda(),
                "campaign": campaign.campaign_pda,
                "milestone": tranche.milestone.onchain_milestone_pda,
            },
            "internal": {"tranche_id": str(tranche.id)},
        },
    )
    AuditLog.objects.create(
        actor=user,
        action="funding.admin_open_refunds_prepared",
        object_type="campaign",
        object_id=str(campaign.id),
        metadata={"tranche_id": str(tranche.id)},
    )
    return intent


@transaction.atomic
def prepare_refund(campaign: Campaign, user):
    _require_sandbox()
    campaign = Campaign.objects.select_for_update().get(pk=campaign.pk)
    if campaign.status != CampaignStatus.REFUNDING:
        raise FundingError("This campaign is not in refund mode.", "invalid_state")
    wallet = _wallet_for(user)
    if not wallet:
        raise FundingError("Wallet is missing.", "wallet_missing")
    contribution = Contribution.objects.filter(
        campaign=campaign, contributor_wallet=wallet
    ).first()
    if contribution is None:
        raise FundingError("No contribution found for this wallet.", "contribution_missing")
    if contribution.claimed:
        raise FundingError("This contribution has already been refunded.", "already_refunded")
    intent = prepare_intent(
        intent="funding.refund",
        object_type="campaign",
        object_id=campaign.id,
        payload={
            "instruction": "refund",
            "program_id": settings.PROGRAM_ID,
            "signer": wallet,
            "account": campaign.campaign_pda,
            "args": {"campaign_id_hex": campaign.id.hex},
            "accounts": {
                "contributor": wallet,
                "campaign": campaign.campaign_pda,
                "contribution": contribution.contribution_pda
                or pdas.contribution_pda(campaign.campaign_pda, wallet),
                "vault": campaign.vault_pda,
                "system_program": SYSTEM_PROGRAM,
            },
            "internal": {"contribution_id": str(contribution.id)},
        },
    )
    return intent
