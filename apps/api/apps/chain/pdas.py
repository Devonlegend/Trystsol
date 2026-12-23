"""PDA derivation shared by the API and the indexer.

Uses solders so the addresses match the Anchor program exactly.
"""

from __future__ import annotations

import uuid

from django.conf import settings
from solders.pubkey import Pubkey


class PdaError(ValueError):
    pass


def program_id() -> Pubkey:
    try:
        return Pubkey.from_string(settings.PROGRAM_ID)
    except Exception as exc:  # solders raises ValueError subclasses
        raise PdaError("PROGRAM_ID is not a valid Solana address.") from exc


def find_pda(seeds: list[bytes]) -> str:
    address, _bump = Pubkey.find_program_address(seeds, program_id())
    return str(address)


def registry_pda() -> str:
    return find_pda([b"registry"])


def reviewer_pda(wallet: str) -> str:
    return find_pda(
        [
            b"reviewer",
            bytes(Pubkey.from_string(registry_pda())),
            bytes(Pubkey.from_string(wallet)),
        ]
    )


def project_pda(project_id: uuid.UUID) -> str:
    return find_pda([b"project", project_id.bytes])


def milestone_pda(project_address: str, milestone_id: uuid.UUID) -> str:
    return find_pda(
        [b"milestone", bytes(Pubkey.from_string(project_address)), milestone_id.bytes]
    )


def criteria_pda(criteria_id: uuid.UUID) -> str:
    return find_pda([b"criteria", criteria_id.bytes])


def verification_pda(milestone_address: str, round_number: int, reviewer_wallet: str) -> str:
    if not 0 < round_number <= 65535:
        raise PdaError("Round must fit in u16 and be at least 1.")
    return find_pda(
        [
            b"verification",
            bytes(Pubkey.from_string(milestone_address)),
            round_number.to_bytes(2, "little"),
            bytes(Pubkey.from_string(reviewer_wallet)),
        ]
    )


def campaign_pda(campaign_id: uuid.UUID) -> str:
    return find_pda([b"campaign", campaign_id.bytes])


def vault_pda(campaign_address: str) -> str:
    return find_pda([b"vault", bytes(Pubkey.from_string(campaign_address))])


def contribution_pda(campaign_address: str, contributor_wallet: str) -> str:
    return find_pda(
        [
            b"contribution",
            bytes(Pubkey.from_string(campaign_address)),
            bytes(Pubkey.from_string(contributor_wallet)),
        ]
    )


def release_approval_pda(
    campaign_address: str, milestone_address: str, reviewer_wallet: str
) -> str:
    return find_pda(
        [
            b"release_approval",
            bytes(Pubkey.from_string(campaign_address)),
            bytes(Pubkey.from_string(milestone_address)),
            bytes(Pubkey.from_string(reviewer_wallet)),
        ]
    )
