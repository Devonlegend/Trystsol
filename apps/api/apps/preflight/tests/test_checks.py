import base64
from unittest.mock import patch

from django.test import SimpleTestCase
from solders.hash import Hash
from solders.instruction import AccountMeta, Instruction
from solders.keypair import Keypair
from solders.message import Message
from solders.pubkey import Pubkey
from solders.transaction import Transaction

from apps.preflight import checks


def build_transaction(program_id: Pubkey) -> str:
    payer = Keypair()
    instruction = Instruction(
        program_id,
        b"\x00",
        [
            AccountMeta(payer.pubkey(), True, True),
            AccountMeta(Pubkey.new_unique(), True, False),
        ],
    )
    message = Message.new_with_blockhash(
        [instruction], payer.pubkey(), Hash.default()
    )
    return base64.b64encode(bytes(Transaction.new_unsigned(message))).decode()


def metadata_bytes(is_mutable: bool) -> bytes:
    def string(value: str) -> bytes:
        encoded = value.encode()
        return len(encoded).to_bytes(4, "little") + encoded

    data = b"\x04" + b"\x01" * 32 + b"\x02" * 32
    data += string("Example") + string("EXM") + string("https://example.test/meta.json")
    data += (500).to_bytes(2, "little")
    data += b"\x00"  # no creators
    data += b"\x01"  # primary sale happened
    data += b"\x01" if is_mutable else b"\x00"
    return data


class ContractCheckTests(SimpleTestCase):
    def facts(self, **overrides):
        facts = {
            "found": True,
            "mint_authority": None,
            "freeze_authority": None,
            "token_program": "spl-token",
            "owner_program": checks.TOKEN_PROGRAM_ID,
            "extensions": [],
            "supply": "1000",
            "decimals": 6,
            "is_initialized": True,
        }
        facts.update(overrides)
        return facts

    def test_absent_authorities_are_no_issue(self):
        from django.utils import timezone

        result = checks.mint_contract_checks(
            mint="So11111111111111111111111111111111111111112",
            chain="devnet",
            facts=self.facts(),
            now=timezone.now(),
        )
        by_id = {item["id"]: item for item in result}
        self.assertEqual(by_id["contract.mint_authority"]["status"], checks.OK)
        self.assertEqual(by_id["contract.freeze_authority"]["status"], checks.OK)
        self.assertEqual(by_id["contract.extensions"]["status"], checks.NA)

    def test_present_authority_needs_attention(self):
        from django.utils import timezone

        result = checks.mint_contract_checks(
            mint="So11111111111111111111111111111111111111112",
            chain="devnet",
            facts=self.facts(mint_authority="9xQeWvG816bUx9EPjHmaT23yvVM2ZWbrrpZb9PusVFin"),
            now=timezone.now(),
        )
        by_id = {item["id"]: item for item in result}
        self.assertEqual(by_id["contract.mint_authority"]["status"], checks.ATTENTION)

    def test_risky_token_2022_extension_needs_attention(self):
        from django.utils import timezone

        result = checks.mint_contract_checks(
            mint="So11111111111111111111111111111111111111112",
            chain="devnet",
            facts=self.facts(
                token_program="token-2022",
                owner_program=checks.TOKEN_2022_PROGRAM_ID,
                extensions=[{"extension": "permanentDelegate", "state": {}}],
            ),
            now=timezone.now(),
        )
        extension = {item["id"]: item for item in result}["contract.extensions"]
        self.assertEqual(extension["status"], checks.ATTENTION)
        self.assertEqual(extension["observed"]["attention"], ["permanentDelegate"])

    def test_pausable_extension_is_flagged(self):
        from django.utils import timezone

        result = checks.mint_contract_checks(
            mint="So11111111111111111111111111111111111111112",
            chain="devnet",
            facts=self.facts(
                token_program="token-2022",
                owner_program=checks.TOKEN_2022_PROGRAM_ID,
                extensions=[{"extension": "pausableConfig", "state": {}}],
            ),
            now=timezone.now(),
        )
        extension = {item["id"]: item for item in result}["contract.extensions"]
        self.assertEqual(extension["observed"]["attention"], ["pausableConfig"])


class MetadataTests(SimpleTestCase):
    def test_parses_mutability_prefix(self):
        parsed = checks.parse_metadata(metadata_bytes(True))
        self.assertIsNotNone(parsed)
        self.assertTrue(parsed["is_mutable"])

    def test_immutable_metadata_is_parsed(self):
        parsed = checks.parse_metadata(metadata_bytes(False))
        self.assertFalse(parsed["is_mutable"])

    def test_truncated_metadata_is_not_parsed(self):
        self.assertIsNone(checks.parse_metadata(b"\x04\x01"))

    def test_missing_metadata_account_is_unknown(self):
        from django.utils import timezone

        with patch.object(checks.solana_rpc, "call", return_value={"value": None}):
            check = checks.metadata_check(
                mint="So11111111111111111111111111111111111111112",
                chain="devnet",
                now=timezone.now(),
            )
        self.assertEqual(check["status"], checks.UNKNOWN)


class ConcentrationTests(SimpleTestCase):
    def test_concentration_is_computed_from_sampled_accounts(self):
        from django.utils import timezone

        accounts = {
            "value": [
                {"address": "acct1", "amount": "400"},
                {"address": "acct2", "amount": "200"},
            ]
        }
        owner_payload = {
            "value": {
                "data": {"parsed": {"info": {"owner": "wallet1"}}},
            }
        }

        def fake_call(chain, method, params, timeout=10.0):
            if method == "getTokenLargestAccounts":
                return accounts
            if method == "getMultipleAccounts":
                return {
                    "value": [
                        {"data": {"parsed": {"info": {"owner": "wallet1"}}}}
                        for _ in params[0]
                    ]
                }
            if method == "getAccountInfo":
                return owner_payload
            raise AssertionError(method)

        with patch.object(checks.solana_rpc, "call", side_effect=fake_call):
            check, holders = checks.concentration_check(
                mint="So11111111111111111111111111111111111111112",
                chain="devnet",
                facts={"found": True, "supply": "1000"},
                now=timezone.now(),
            )

        self.assertEqual(check["observed"]["top1_pct"], 40.0)
        self.assertEqual(check["observed"]["top10_pct"], 60.0)
        self.assertEqual(check["status"], checks.ATTENTION)
        self.assertEqual(holders[0]["owner"], "wallet1")

    def test_missing_supply_is_unknown(self):
        from django.utils import timezone

        check, holders = checks.concentration_check(
            mint="So11111111111111111111111111111111111111112",
            chain="devnet",
            facts={"found": True, "supply": "0"},
            now=timezone.now(),
        )
        self.assertEqual(check["status"], checks.UNKNOWN)
        self.assertEqual(holders, [])


class LiquidityTests(SimpleTestCase):
    def test_devnet_liquidity_is_not_applicable(self):
        from django.utils import timezone

        with patch.object(checks.jupiter, "fetch_price") as fetch_price:
            check = checks.liquidity_check(
                mint="So11111111111111111111111111111111111111112",
                chain="devnet",
                now=timezone.now(),
            )
        self.assertEqual(check["status"], checks.NA)
        fetch_price.assert_not_called()

    def test_limited_mainnet_liquidity_needs_attention(self):
        from django.utils import timezone

        price = {"liquidity": 5000, "blockId": 123}
        with patch.object(checks.jupiter, "fetch_price", return_value=price):
            check = checks.liquidity_check(
                mint="JUPyiwrYJFskUPiHa7hkeR8VUtAeFoSYbKedZNsDvCN",
                chain="mainnet",
                now=timezone.now(),
            )
        self.assertEqual(check["status"], checks.ATTENTION)
        self.assertEqual(check["observed"]["liquidity_usd"], 5000.0)
        self.assertEqual(check["observed"]["attention_below_usd"], checks.LIQUIDITY_ATTENTION_USD)

    def test_sufficient_mainnet_liquidity_is_no_issue(self):
        from django.utils import timezone

        price = {"liquidity": 50000, "blockId": 123}
        with patch.object(checks.jupiter, "fetch_price", return_value=price):
            check = checks.liquidity_check(
                mint="JUPyiwrYJFskUPiHa7hkeR8VUtAeFoSYbKedZNsDvCN",
                chain="mainnet",
                now=timezone.now(),
            )
        self.assertEqual(check["status"], checks.OK)

    def test_missing_liquidity_is_unknown(self):
        from django.utils import timezone

        with patch.object(checks.jupiter, "fetch_price", return_value=None):
            check = checks.liquidity_check(
                mint="JUPyiwrYJFskUPiHa7hkeR8VUtAeFoSYbKedZNsDvCN",
                chain="mainnet",
                now=timezone.now(),
            )
        self.assertEqual(check["status"], checks.UNKNOWN)

    def test_jupiter_error_is_unknown(self):
        from django.utils import timezone

        from apps.integrations import jupiter

        with patch.object(
            checks.jupiter, "fetch_price", side_effect=jupiter.IntegrationError("rate limit")
        ):
            check = checks.liquidity_check(
                mint="JUPyiwrYJFskUPiHa7hkeR8VUtAeFoSYbKedZNsDvCN",
                chain="mainnet",
                now=timezone.now(),
            )
        self.assertEqual(check["status"], checks.UNKNOWN)
        self.assertIn("rate limit", check["observed"]["error"])


class RpcErrorTests(SimpleTestCase):
    def test_rate_limit_has_a_clear_message(self):
        from unittest.mock import patch

        from apps.integrations import solana_rpc

        class Response:
            status_code = 200

            @staticmethod
            def json():
                return {"jsonrpc": "2.0", "id": 1, "error": {"code": 429, "message": "Too many requests"}}

        with patch.object(solana_rpc.httpx, "post", return_value=Response()):
            with self.assertRaisesMessage(solana_rpc.SolanaRpcError, "rate limit"):
                solana_rpc.call("mainnet", "getTokenLargestAccounts", ["mint"])


class TransactionTests(SimpleTestCase):
    def test_system_program_transaction_is_allowed(self):
        from django.utils import timezone

        raw = build_transaction(Pubkey.from_string(checks.SYSTEM_PROGRAM_ID))
        result = checks.transaction_checks(raw_b64=raw, now=timezone.now())
        by_id = {item["id"]: item for item in result}
        self.assertEqual(by_id["transaction.decodable"]["status"], checks.OK)
        self.assertEqual(by_id["transaction.programs"]["status"], checks.OK)

    def test_unknown_program_needs_attention(self):
        from django.utils import timezone

        raw = build_transaction(Pubkey.new_unique())
        result = checks.transaction_checks(raw_b64=raw, now=timezone.now())
        programs = {item["id"]: item for item in result}["transaction.programs"]
        self.assertEqual(programs["status"], checks.ATTENTION)
        self.assertEqual(len(programs["observed"]["outside_allowlist"]), 1)

    def test_invalid_transaction_is_unknown(self):
        from django.utils import timezone

        result = checks.transaction_checks(raw_b64="not-base64!!", now=timezone.now())
        self.assertEqual(result[0]["status"], checks.UNKNOWN)
        self.assertFalse(result[0]["observed"]["decoded"])
