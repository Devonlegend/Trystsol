from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field


class LaunchProviderError(Exception):
    def __init__(self, message: str, code: str = "launch_provider_error", http_status: int = 400):
        super().__init__(message)
        self.code = code
        self.http_status = http_status


@dataclass
class BuildResult:
    provider: str
    cluster: str
    config_address: str
    base_mint: str
    pool_address: str
    unsigned_transaction: str
    blockhash: str = ""
    last_valid_block_height: int | None = None
    required_signers: list[str] = field(default_factory=list)
    raw: dict = field(default_factory=dict)


@dataclass
class SubmitResult:
    signatures: list[str] = field(default_factory=list)
    slot: int | None = None
    raw: dict = field(default_factory=dict)


class LaunchProvider(ABC):
    """Provider-neutral launch lifecycle.

    ``build`` returns an unsigned transaction; the founder signs it in their own
    wallet. ``submit`` sends the signed transaction and confirms it. ``status``
    reads provider/on-chain state.
    """

    name: str

    @abstractmethod
    def capabilities(self) -> dict:
        raise NotImplementedError

    @abstractmethod
    def build(self, launch) -> BuildResult:
        raise NotImplementedError

    @abstractmethod
    def submit(self, launch, signed_transactions: list[str]) -> SubmitResult:
        raise NotImplementedError

    @abstractmethod
    def status(self, launch) -> dict:
        raise NotImplementedError
