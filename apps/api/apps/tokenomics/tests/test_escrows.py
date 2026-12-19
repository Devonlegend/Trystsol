import base64
from unittest.mock import patch

from django.test import SimpleTestCase
from solders.pubkey import Pubkey

from apps.tokenomics import escrows

RECIPIENT = "9xQeWvG816bUx9EPjHmaT23yvVM2ZWbrrpZb9PusVFin"
MINT = "So11111111111111111111111111111111111111112"
CREATOR = "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"
ESCROW = "6idu2cYEPBounGgs1E7D8jLdmFbM9ud8nkN84PHqEkey"


def put_key(body: bytearray, offset: int, value: str) -> None:
    body[offset : offset + 32] = bytes(Pubkey.from_string(value))


def put_u64(body: bytearray, offset: int, value: int) -> None:
    body[offset : offset + 8] = value.to_bytes(8, "little")


def jupiter_lock_account(
    *,
    cliff_time: int = 1_800_000_000,
    frequency: int = 2_592_000,
    cliff_amount: int = 0,
    per_period: int = 100,
    periods: int = 10,
    cancelled: int = 0,
) -> bytes:
    body = bytearray(296)
    put_key(body, 0, RECIPIENT)
    put_key(body, 32, MINT)
    put_key(body, 64, CREATOR)
    body[128] = 255  # escrow bump
    body[130] = 1  # cancel mode: creator
    put_u64(body, 136, cliff_time)
    put_u64(body, 144, frequency)
    put_u64(body, 152, cliff_amount)
    put_u64(body, 160, per_period)
    put_u64(body, 168, periods)
    put_u64(body, 184, cliff_time)
    put_u64(body, 192, cancelled)
    return escrows.JUPITER_LOCK_DISCRIMINATOR + bytes(body)


class JupiterLockParserTests(SimpleTestCase):
    def test_parses_schedule_and_computes_unlocks(self):
        raw = jupiter_lock_account()
        now = 1_800_000_000 + 2_592_000 * 3  # three periods after cliff
        parsed = escrows.parse_jupiter_lock(raw, now)
        self.assertIsNotNone(parsed)
        self.assertEqual(parsed["recipient"], RECIPIENT)
        self.assertEqual(parsed["total"], "1000")
        self.assertEqual(parsed["unlocked"], "300")
        self.assertEqual(parsed["unvested"], "700")
        self.assertFalse(parsed["cancelled"])

    def test_before_cliff_nothing_is_unlocked(self):
        raw = jupiter_lock_account(cliff_amount=100)
        parsed = escrows.parse_jupiter_lock(raw, 1_799_999_999)
        self.assertEqual(parsed["unlocked"], "0")

    def test_cliff_amount_unlocks_at_cliff(self):
        raw = jupiter_lock_account(cliff_amount=100)
        parsed = escrows.parse_jupiter_lock(raw, 1_800_000_000)
        self.assertEqual(parsed["unlocked"], "100")

    def test_wrong_discriminator_is_not_parsed(self):
        raw = b"\x00" * 8 + jupiter_lock_account()[8:]
        self.assertIsNone(escrows.parse_jupiter_lock(raw, 1_800_000_000))


class DetectEscrowTests(SimpleTestCase):
    def payload(self, owner: str, raw: bytes) -> dict:
        return {
            "value": {
                "owner": owner,
                "data": [base64.b64encode(raw).decode(), "base64"],
            }
        }

    def test_jupiter_lock_escrow_is_decoded(self):
        raw = jupiter_lock_account()
        with patch.object(
            escrows.solana_rpc,
            "call",
            return_value=self.payload(escrows.JUPITER_LOCK_PROGRAM_ID, raw),
        ):
            detected = escrows.detect_escrow(ESCROW, "devnet", 1_800_000_000)
        self.assertTrue(detected["decoded"])
        self.assertEqual(detected["program"], "Jupiter Lock")
        self.assertEqual(detected["recipient"], RECIPIENT)

    def test_streamflow_escrow_is_identified_but_not_decoded(self):
        with patch.object(
            escrows.solana_rpc,
            "call",
            return_value=self.payload(escrows.STREAMFLOW_DEVNET_PROGRAM_ID, b"\x00"),
        ):
            detected = escrows.detect_escrow(ESCROW, "devnet", 1_800_000_000)
        self.assertFalse(detected["decoded"])
        self.assertEqual(detected["kind"], "stream")

    def test_normal_wallet_is_not_an_escrow(self):
        with patch.object(
            escrows.solana_rpc,
            "call",
            return_value=self.payload("11111111111111111111111111111111", b""),
        ):
            self.assertIsNone(escrows.detect_escrow(RECIPIENT, "devnet", 1_800_000_000))
