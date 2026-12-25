from unittest.mock import patch

from django.core.cache import cache
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from apps.accounts.models import User, UserRole
from apps.preflight import checks, services
from apps.projects.models import ApplicationStatus, Project
from apps.tokenomics.models import PlanStatus, TokenomicsPlan

MINT = "So11111111111111111111111111111111111111112"
WALLET = "9xQeWvG816bUx9EPjHmaT23yvVM2ZWbrrpZb9PusVFin"

TEST_SETTINGS = dict(
    CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}},
    SERVER_RPC_URL="https://rpc.example.test",
    MAINNET_RPC_URL="https://mainnet.rpc.example.test",
)

FACTS = {
    "found": True,
    "mint": MINT,
    "chain": "devnet",
    "owner_program": checks.TOKEN_PROGRAM_ID,
    "token_program": "spl-token",
    "decimals": 6,
    "supply": "1000",
    "mint_authority": None,
    "freeze_authority": None,
    "is_initialized": True,
    "extensions": [],
    "source": "Solana Devnet RPC",
}


def fake_call(chain, method, params, timeout=10.0):
    if method == "getAccountInfo":
        options = params[1] if len(params) > 1 else {}
        if options.get("encoding") == "base64":
            return {"value": None}
        return {"value": {"data": {"parsed": {"info": {"owner": WALLET}}}}}
    if method == "getMultipleAccounts":
        return {
            "value": [
                {"data": {"parsed": {"info": {"owner": WALLET}}}} for _ in params[0]
            ]
        }
    if method == "getTokenLargestAccounts":
        return {"value": [{"address": "acct1", "amount": "600"}]}
    if method == "getTokenAccountsByOwner":
        owner = params[0]
        amounts = {
            WALLET: "600",
            "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA": "400",
        }
        return {
            "value": [
                {
                    "account": {
                        "data": {
                            "parsed": {
                                "info": {"tokenAmount": {"amount": amounts.get(owner, "0")}}
                            }
                        }
                    }
                }
            ]
        }
    raise AssertionError(method)


@override_settings(**TEST_SETTINGS)
class PreflightApiTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient()
    def test_requires_a_subject(self):
        response = self.client.post("/api/preflight/", {"chain": "devnet"}, format="json")
        self.assertEqual(response.status_code, 400)

    def test_mainnet_report_is_supported(self):
        mainnet_facts = {**FACTS, "chain": "mainnet", "source": "Solana Mainnet RPC"}
        with patch.object(
            services.rpc_facts, "get_mint_facts", return_value=mainnet_facts
        ) as get_facts, patch.object(
            checks.solana_rpc, "call", side_effect=fake_call
        ), patch.object(
            checks.jupiter,
            "fetch_price",
            return_value={"liquidity": 50000, "blockId": 123},
        ):
            response = self.client.post(
                "/api/preflight/", {"chain": "mainnet", "mint": MINT}, format="json"
            )
        self.assertEqual(response.status_code, 200, response.content)
        body = response.json()
        self.assertEqual(body["chain"], "mainnet")
        get_facts.assert_called_once_with(MINT, chain="mainnet")
        self.assertIn("Mainnet", " ".join(body["notices"]))
        sources = {
            item["source"]
            for section in body["sections"]
            for item in section["checks"]
        }
        self.assertIn("Solana Mainnet RPC", sources)
        liquidity = {
            item["id"]: item
            for section in body["sections"]
            for item in section["checks"]
        }["market.liquidity"]
        self.assertEqual(liquidity["status"], checks.OK)

    def test_mainnet_limited_liquidity_needs_attention(self):
        mainnet_facts = {**FACTS, "chain": "mainnet", "source": "Solana Mainnet RPC"}
        with patch.object(
            services.rpc_facts, "get_mint_facts", return_value=mainnet_facts
        ), patch.object(
            checks.solana_rpc, "call", side_effect=fake_call
        ), patch.object(
            checks.jupiter,
            "fetch_price",
            return_value={"liquidity": 2500, "blockId": 123},
        ):
            response = self.client.post(
                "/api/preflight/", {"chain": "mainnet", "mint": MINT}, format="json"
            )
        self.assertEqual(response.status_code, 200, response.content)
        liquidity = {
            item["id"]: item
            for section in response.json()["sections"]
            for item in section["checks"]
        }["market.liquidity"]
        self.assertEqual(liquidity["status"], checks.ATTENTION)

    def test_unsupported_chain_is_rejected(self):
        response = self.client.post(
            "/api/preflight/", {"chain": "testnet", "mint": MINT}, format="json"
        )
        self.assertEqual(response.status_code, 400)

    def test_invalid_mint_is_rejected(self):
        response = self.client.post(
            "/api/preflight/", {"chain": "devnet", "mint": "not-a-mint"}, format="json"
        )
        self.assertEqual(response.status_code, 400)

    def test_unknown_project_is_not_found(self):
        response = self.client.post(
            "/api/preflight/",
            {"chain": "devnet", "mint": MINT, "project": "missing"},
            format="json",
        )
        self.assertEqual(response.status_code, 404)

    def test_report_contains_sourced_checks_without_a_score(self):
        with patch.object(
            services.rpc_facts, "get_mint_facts", return_value=FACTS
        ), patch.object(checks.solana_rpc, "call", side_effect=fake_call):
            response = self.client.post(
                "/api/preflight/", {"chain": "devnet", "mint": MINT}, format="json"
            )

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertNotIn("score", body)
        self.assertEqual(body["chain"], "devnet")
        section_ids = [section["id"] for section in body["sections"]]
        self.assertIn("contract", section_ids)
        self.assertIn("tokenomics", section_ids)
        self.assertIn("wallets", section_ids)
        for section in body["sections"]:
            for item in section["checks"]:
                self.assertIn(item["status"], checks.STATUS_VALUES)
                self.assertTrue(item["caveat"])
                self.assertIn("fetched_at", item)
        self.assertIn("not a score", " ".join(body["notices"]))

    def test_get_is_supported_for_shareable_links(self):
        with patch.object(
            services.rpc_facts, "get_mint_facts", return_value=FACTS
        ), patch.object(checks.solana_rpc, "call", side_effect=fake_call):
            response = self.client.get(f"/api/preflight/?mint={MINT}")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["subject"]["mint"], MINT)

    def test_address_param_classifies_a_parsed_mint(self):
        account = {
            "value": {
                "owner": checks.TOKEN_PROGRAM_ID,
                "executable": False,
                "data": {"parsed": {"type": "mint", "info": {}}},
            }
        }
        with patch.object(services.solana_rpc, "call", return_value=account):
            kind, mint, wallet = services._classify_address(MINT, "mainnet")
        self.assertEqual((kind, mint, wallet), ("mint", MINT, None))

    def test_address_param_classifies_a_token_account(self):
        account = {
            "value": {
                "owner": checks.TOKEN_PROGRAM_ID,
                "executable": False,
                "data": {"parsed": {"type": "account", "info": {}}},
            }
        }
        with patch.object(services.solana_rpc, "call", return_value=account):
            kind, mint, wallet = services._classify_address(WALLET, "mainnet")
        self.assertEqual((kind, mint, wallet), ("token_account", None, None))

    def test_address_param_classifies_a_program_address(self):
        account = {
            "value": {
                "owner": "BPFLoaderUpgradeab1e11111111111111111111111",
                "executable": True,
                "data": {},
            }
        }
        with patch.object(services.solana_rpc, "call", return_value=account):
            kind, mint, wallet = services._classify_address(WALLET, "mainnet")
        self.assertEqual((kind, mint, wallet), ("program", None, None))

    def test_address_param_classifies_an_empty_address_as_unknown(self):
        with patch.object(services.solana_rpc, "call", return_value={"value": None}):
            kind, mint, wallet = services._classify_address(WALLET, "mainnet")
        self.assertEqual((kind, mint, wallet), ("unknown", None, None))

    def test_address_param_classifies_an_unrecognised_owner_as_unknown(self):
        account = {
            "value": {
                "owner": "Stake11111111111111111111111111111111111111",
                "executable": False,
                "data": {},
            }
        }
        with patch.object(services.solana_rpc, "call", return_value=account):
            kind, mint, wallet = services._classify_address(WALLET, "mainnet")
        self.assertEqual((kind, mint, wallet), ("unknown", None, None))

    def test_address_param_classifies_a_wallet(self):
        account = {
            "value": {
                "owner": checks.SYSTEM_PROGRAM_ID,
                "executable": False,
                "data": {},
            }
        }
        with patch.object(services.solana_rpc, "call", return_value=account):
            kind, mint, wallet = services._classify_address(WALLET, "mainnet")
        self.assertEqual((kind, mint, wallet), ("wallet", None, WALLET))

    def test_address_param_reports_a_token_account_without_wallet_checks(self):
        with patch.object(
            services,
            "_classify_address",
            return_value=("token_account", None, None),
        ):
            response = self.client.post(
                "/api/preflight/",
                {"chain": "mainnet", "address": WALLET},
                format="json",
            )
        self.assertEqual(response.status_code, 200, response.content)
        body = response.json()
        self.assertEqual(body["subject"]["address_kind"], "token_account")
        self.assertIsNone(body["subject"]["wallet"])
        address_sections = [item for item in body["sections"] if item["id"] == "address"]
        self.assertEqual(len(address_sections), 1)
        self.assertEqual(address_sections[0]["checks"][0]["id"], "address.kind")

    def test_preflight_rate_limit_is_per_visitor_behind_cloudflare(self):
        from apps.preflight.views import PreflightThrottle

        with patch.object(PreflightThrottle, "THROTTLE_RATES", {"preflight": "1/min"}):
            cache.clear()
            first = self.client.post(
                "/api/preflight/",
                {"chain": "devnet"},
                format="json",
                HTTP_CF_CONNECTING_IP="203.0.113.10",
            )
            second = self.client.post(
                "/api/preflight/",
                {"chain": "devnet"},
                format="json",
                HTTP_CF_CONNECTING_IP="203.0.113.10",
            )
            other_visitor = self.client.post(
                "/api/preflight/",
                {"chain": "devnet"},
                format="json",
                HTTP_CF_CONNECTING_IP="203.0.113.11",
            )
        self.assertEqual(first.status_code, 400)
        self.assertEqual(second.status_code, 429)
        self.assertEqual(other_visitor.status_code, 400)

    def test_preflight_rate_limit_has_a_friendly_message(self):
        from apps.preflight.views import PreflightThrottle

        with patch.object(PreflightThrottle, "THROTTLE_RATES", {"preflight": "2/min"}):
            cache.clear()
            self.client.post("/api/preflight/", {"chain": "devnet"}, format="json")
            self.client.post("/api/preflight/", {"chain": "devnet"}, format="json")
            limited = self.client.post(
                "/api/preflight/", {"chain": "devnet"}, format="json"
            )
        self.assertEqual(limited.status_code, 429)
        body = limited.json()
        self.assertEqual(body["error"]["code"], "rate_limited")
        self.assertIn("Too many checks", body["error"]["message"])

    def test_declared_labels_are_included_for_an_approved_project(self):
        founder = User.objects.create_user(role=UserRole.FOUNDER, display_name="Orbit")
        project = Project.objects.create(
            founder=founder,
            name="Orbit",
            slug="orbit",
            description="A project.",
            application_status=ApplicationStatus.APPROVED,
        )
        project.wallet_labels.create(
            wallet=WALLET,
            role="team",
            declared_by=founder,
        )
        with patch.object(
            services.rpc_facts, "get_mint_facts", return_value=FACTS
        ), patch.object(checks.solana_rpc, "call", side_effect=fake_call):
            response = self.client.post(
                "/api/preflight/",
                {"chain": "devnet", "mint": MINT, "project": "orbit"},
                format="json",
            )

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["declared_labels"][0]["wallet"], WALLET)
        allocation = {
            item["id"]: item
            for item in body["sections"][1]["checks"]
            if item["id"] == "tokenomics.declared_allocation"
        }["tokenomics.declared_allocation"]
        self.assertEqual(allocation["observed"]["matched_top_holders"][0]["role"], "team")


@override_settings(**TEST_SETTINGS)
class TokenomicsReportTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient()
        self.founder = User.objects.create_user(
            role=UserRole.FOUNDER, display_name="Orbit"
        )
        self.admin = User.objects.create_user(
            role=UserRole.ADMIN, display_name="Admin"
        )
        self.project = Project.objects.create(
            founder=self.founder,
            name="Orbit",
            slug="orbit",
            description="A project.",
            application_status=ApplicationStatus.APPROVED,
        )
        self.plan = TokenomicsPlan.objects.create(
            project=self.project,
            mint=MINT,
            total_supply="1000",
            source="founder_declared",
            buckets=[
                {
                    "bucket": "team",
                    "label": "Team",
                    "wallet": WALLET,
                    "token_account": "",
                    "amount": "600",
                    "vesting": {
                        "start": "2026-01-01",
                        "cliff_days": 0,
                        "duration_days": 365,
                    },
                },
                {
                    "bucket": "treasury",
                    "label": "Treasury",
                    "wallet": "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA",
                    "token_account": "",
                    "amount": "400",
                    "vesting": None,
                },
            ],
            status=PlanStatus.APPROVED,
            proposed_by=self.founder,
            decided_by=self.admin,
        )

    def test_approved_plan_verifies_buckets_and_circulating_supply(self):
        with patch.object(
            services.rpc_facts, "get_mint_facts", return_value=FACTS
        ), patch.object(checks.solana_rpc, "call", side_effect=fake_call):
            response = self.client.post(
                "/api/preflight/",
                {"chain": "devnet", "mint": MINT, "project": "orbit"},
                format="json",
            )

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertIsNotNone(body["declared_tokenomics"])
        tokenomics = {
            item["id"]: item
            for section in body["sections"]
            if section["id"] == "tokenomics"
            for item in section["checks"]
        }
        self.assertIn("tokenomics.plan", tokenomics)
        self.assertIn("tokenomics.circulating", tokenomics)
        self.assertIn("tokenomics.insider", tokenomics)
        self.assertTrue(tokenomics["tokenomics.circulating"]["observed"]["complete"])
        self.assertEqual(tokenomics["tokenomics.insider"]["observed"]["pct"], 60.0)
        self.assertNotIn("score", body)

    def test_project_only_uses_the_plan_mint(self):
        with patch.object(
            services.rpc_facts, "get_mint_facts", return_value=FACTS
        ), patch.object(checks.solana_rpc, "call", side_effect=fake_call):
            response = self.client.post(
                "/api/preflight/", {"project": "orbit"}, format="json"
            )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["subject"]["mint"], MINT)
