from __future__ import annotations

import logging
import uuid

from django.conf import settings
from django.db import transaction

from apps.common.models import AuditLog
from apps.projects.models import ApplicationStatus, Project

from .models import Launch, LaunchStatus
from .providers import LaunchProviderError, get_provider

logger = logging.getLogger(__name__)


class LaunchError(Exception):
    def __init__(self, message: str, code: str = "launch_invalid", http_status: int = 400):
        super().__init__(message)
        self.code = code
        self.http_status = http_status


def _wallet_for(user) -> str | None:
    wallet = user.wallets.filter(is_primary=True).first() or user.wallets.first()
    return wallet.address if wallet else None


def _require_manage(launch: Launch, user) -> None:
    if user.is_admin or launch.project.founder_id == user.id:
        return
    raise LaunchError(
        "Only the project founder can manage this launch.",
        "forbidden",
        http_status=403,
    )


def _link_project_mint(launch: Launch, actor) -> None:
    """Expose a confirmed Devnet mint on the project without touching token_mint."""
    if launch.status != LaunchStatus.CONFIRMED or not launch.base_mint:
        return
    project = launch.project
    if project.devnet_token_mint == launch.base_mint:
        return
    previous = project.devnet_token_mint
    project.devnet_token_mint = launch.base_mint
    project.save(update_fields=["devnet_token_mint", "updated_at"])
    AuditLog.objects.create(
        actor=actor,
        action="project.devnet_token_mint_linked",
        object_type="project",
        object_id=str(project.id),
        metadata={
            "previous": previous,
            "devnet_token_mint": launch.base_mint,
            "launch_id": str(launch.id),
        },
    )


def launch_summary(launch: Launch) -> dict:
    return {
        "id": launch.id,
        "project_id": launch.project_id,
        "provider": launch.provider,
        "cluster": launch.cluster,
        "status": launch.status,
        "name": launch.name,
        "symbol": launch.symbol,
        "uri": launch.uri,
        "description": launch.description,
        "creator_wallet": launch.creator_wallet,
        "base_mint": launch.base_mint,
        "config_address": launch.config_address,
        "pool_address": launch.pool_address,
        "unsigned_transaction": launch.unsigned_transaction,
        "blockhash": launch.blockhash,
        "last_valid_block_height": launch.last_valid_block_height,
        "required_signers": launch.required_signers,
        "signatures": launch.signatures,
        "provider_payload": launch.provider_payload,
        "error": launch.error,
        "created_at": launch.created_at,
        "updated_at": launch.updated_at,
    }


@transaction.atomic
def create_launch(
    project: Project, user, data: dict, *, base_url: str = ""
) -> Launch:
    if project.founder_id != user.id:
        raise LaunchError(
            "Only the project founder can create a launch.", "forbidden", http_status=403
        )
    if project.application_status != ApplicationStatus.APPROVED:
        raise LaunchError("Project is not approved.", "project_not_approved")
    wallet = _wallet_for(user)
    if not wallet:
        raise LaunchError("Founder has no linked wallet.", "wallet_missing")

    launch_id = uuid.uuid4()
    uri = (data.get("uri") or "").strip()
    if not uri:
        root = (base_url or getattr(settings, "PUBLIC_API_BASE_URL", "")).rstrip("/")
        if not root:
            raise LaunchError(
                "Metadata hosting is not configured.", "metadata_uri_missing", http_status=503
            )
        uri = f"{root}/api/launches/{launch_id}/metadata.json"

    launch = Launch.objects.create(
        id=launch_id,
        project=project,
        created_by=user,
        provider=getattr(settings, "LAUNCH_PROVIDER", "meteora_dbc"),
        cluster=getattr(settings, "LAUNCH_CLUSTER", "devnet"),
        status=LaunchStatus.DRAFT,
        name=data["name"],
        symbol=data["symbol"],
        uri=uri,
        description=data.get("description", ""),
        creator_wallet=wallet,
        base_mint=data.get("base_mint", ""),
        config_address=data.get("config_address", ""),
    )
    AuditLog.objects.create(
        actor=user,
        action="launch.created",
        object_type="launch",
        object_id=str(launch.id),
        metadata={"provider": launch.provider, "symbol": launch.symbol},
    )
    return launch


@transaction.atomic
def build_launch(launch: Launch, user) -> Launch:
    _require_manage(launch, user)
    launch = Launch.objects.select_for_update().select_related("project").get(pk=launch.pk)
    if launch.status not in (LaunchStatus.DRAFT, LaunchStatus.FAILED):
        raise LaunchError(
            "Only a draft or failed launch can be built again.", "invalid_state"
        )
    provider = get_provider(launch.provider)
    try:
        result = provider.build(launch)
    except LaunchProviderError as exc:
        launch.status = LaunchStatus.FAILED
        launch.error = str(exc)
        launch.save(update_fields=["status", "error", "updated_at"])
        raise

    launch.base_mint = result.base_mint or launch.base_mint
    launch.config_address = result.config_address or launch.config_address
    launch.pool_address = result.pool_address
    launch.unsigned_transaction = result.unsigned_transaction
    launch.blockhash = result.blockhash
    launch.last_valid_block_height = result.last_valid_block_height
    launch.required_signers = result.required_signers
    launch.provider_payload = result.raw
    launch.status = LaunchStatus.AWAITING_SIGNATURE
    launch.error = ""
    launch.save(
        update_fields=[
            "base_mint",
            "config_address",
            "pool_address",
            "unsigned_transaction",
            "blockhash",
            "last_valid_block_height",
            "required_signers",
            "provider_payload",
            "status",
            "error",
            "updated_at",
        ]
    )
    AuditLog.objects.create(
        actor=user,
        action="launch.built",
        object_type="launch",
        object_id=str(launch.id),
        metadata={"provider": launch.provider, "pool": launch.pool_address},
    )
    return launch


@transaction.atomic
def submit_launch(launch: Launch, user, signed_transactions: list[str]) -> Launch:
    _require_manage(launch, user)
    launch = Launch.objects.select_for_update().select_related("project").get(pk=launch.pk)
    if launch.status != LaunchStatus.AWAITING_SIGNATURE:
        raise LaunchError(
            "Build the launch before submitting a signed transaction.", "invalid_state"
        )
    provider = get_provider(launch.provider)
    try:
        result = provider.submit(launch, signed_transactions)
    except LaunchProviderError as exc:
        launch.status = LaunchStatus.FAILED
        launch.error = str(exc)
        launch.save(update_fields=["status", "error", "updated_at"])
        raise

    launch.signatures = [*launch.signatures, *result.signatures]
    launch.provider_payload = {**launch.provider_payload, "submit": result.raw}
    launch.status = LaunchStatus.CONFIRMED
    launch.error = ""
    launch.save(
        update_fields=[
            "signatures",
            "provider_payload",
            "status",
            "error",
            "updated_at",
        ]
    )
    AuditLog.objects.create(
        actor=user,
        action="launch.submitted",
        object_type="launch",
        object_id=str(launch.id),
        metadata={"signatures": result.signatures, "slot": result.slot},
    )
    _link_project_mint(launch, user)
    return launch


def refresh_launch(launch: Launch, user) -> Launch:
    _require_manage(launch, user)
    provider = get_provider(launch.provider)
    try:
        status = provider.status(launch)
    except LaunchProviderError as exc:
        raise LaunchError(str(exc), exc.code) from exc

    launch.provider_payload = {**launch.provider_payload, "status": status}
    update_fields = ["provider_payload", "updated_at"]
    if status.get("found"):
        launch.status = LaunchStatus.CONFIRMED
        update_fields.append("status")
        pool = status.get("pool")
        if isinstance(pool, str) and pool and not launch.pool_address:
            launch.pool_address = pool
            update_fields.append("pool_address")
    launch.save(update_fields=update_fields)
    if launch.status == LaunchStatus.CONFIRMED:
        _link_project_mint(launch, user)
    return launch
