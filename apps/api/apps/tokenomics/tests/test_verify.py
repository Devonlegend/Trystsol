import datetime as dt
from types import SimpleNamespace
from unittest.mock import patch

from django.test import SimpleTestCase

from apps.tokenomics import verify

MINT = "So11111111111111111111111111111111111111112"


class VestingTests(SimpleTestCase):
    vesting = {"start": "2026-01-01", "cliff_days": 100, "duration_days": 200}

    def test_cliff_has_no_vesting(self):
        now = dt.datetime(2026, 3, 1, tzinfo=dt.timezone.utc)
        vested, unvested = verify.vesting_state(1000, self.vesting, now)
        self.assertEqual((vested, unvested), (0, 1000))

    def test_linear_midpoint(self):
        now = dt.datetime(2026, 1, 1, tzinfo=dt.timezone.utc) + dt.timedelta(days=150)
        vested, unvested = verify.vesting_state(1000, self.vesting, now)
        self.assertEqual(vested, 500)
        self.assertEqual(unvested, 500)

    def test_fully_vested_after_duration(self):
        now = dt.datetime(2026, 1, 1, tzinfo=dt.timezone.utc) + dt.timedelta(days=200)
        vested, unvested = verify.vesting_state(1000, self.vesting, now)
        self.assertEqual((vested, unvested), (1000, 0))


class VerifyPlanTests(SimpleTestCase):
    now = dt.datetime(2026, 6, 1, tzinfo=dt.timezone.utc)

    def setUp(self):
        patcher = patch.object(verify.escrows, "detect_escrow", return_value=None)
        patcher.start()
        self.addCleanup(patcher.stop)

    def plan(self, buckets, total_supply="1000"):
        return SimpleNamespace(mint=MINT, total_supply=total_supply, buckets=buckets)

    def test_matched_buckets_produce_a_complete_circulating_figure(self):
        plan = self.plan(
            [
                {
                    "bucket": "team",
                    "label": "Team",
                    "wallet": "team",
                    "amount": "400",
                    "vesting": {
                        "start": "2026-01-01",
                        "cliff_days": 0,
                        "duration_days": 365,
                    },
                },
                {"bucket": "treasury", "label": "Treasury", "wallet": "treasury", "amount": "100"},
                {"bucket": "liquidity", "label": "Liquidity", "wallet": "liquidity", "amount": "500"},
            ]
        )
        balances = {"team": 400, "treasury": 100, "liquidity": 500}
        with patch.object(
            verify, "_owner_balance", side_effect=lambda owner, *_: balances[owner]
        ):
            result = verify.verify_plan(
                plan, chain="devnet", now=self.now, onchain_supply=1000
            )

        self.assertEqual(result["coverage_pct"], 100.0)
        self.assertEqual(result["aggregates"]["insider_pct"], 40.0)
        self.assertEqual(result["aggregates"]["treasury_observed"], "100")
        self.assertEqual(
            [item["status"] for item in result["buckets"]],
            ["observed_match", "observed_match", "observed_match"],
        )
        self.assertTrue(result["aggregates"]["circulating_complete"])

    def test_shortfall_blocks_the_circulating_figure(self):
        plan = self.plan(
            [
                {"bucket": "team", "label": "Team", "wallet": "team", "amount": "1000"},
            ]
        )
        with patch.object(verify, "_owner_balance", return_value=600):
            result = verify.verify_plan(
                plan, chain="devnet", now=self.now, onchain_supply=1000
            )
        self.assertEqual(result["buckets"][0]["status"], "observed_shortfall")
        self.assertFalse(result["aggregates"]["circulating_complete"])
        self.assertTrue(result["aggregates"]["circulating_reasons"])

    def test_declared_only_bucket_is_unknown(self):
        plan = self.plan(
            [{"bucket": "community", "label": "Community", "amount": "1000"}]
        )
        result = verify.verify_plan(
            plan, chain="devnet", now=self.now, onchain_supply=1000
        )
        self.assertEqual(result["buckets"][0]["status"], "declared_only")
        self.assertFalse(result["aggregates"]["circulating_complete"])

    def test_vesting_without_backing_needs_attention(self):
        plan = self.plan(
            [
                {
                    "bucket": "team",
                    "label": "Team",
                    "wallet": "team",
                    "amount": "1000",
                    "vesting": {
                        "start": "2026-12-01",
                        "cliff_days": 0,
                        "duration_days": 365,
                    },
                }
            ]
        )
        with patch.object(verify, "_owner_balance", return_value=500):
            result = verify.verify_plan(
                plan, chain="devnet", now=self.now, onchain_supply=1000
            )
        self.assertEqual(result["buckets"][0]["unvested"], "1000")
        self.assertFalse(result["buckets"][0]["escrow_backed"])
        self.assertFalse(result["aggregates"]["circulating_complete"])


class EscrowVerificationTests(SimpleTestCase):
    now = dt.datetime(2026, 6, 1, tzinfo=dt.timezone.utc)

    def plan(self, buckets):
        return SimpleNamespace(mint=MINT, total_supply="1000", buckets=buckets)

    def test_jupiter_lock_escrow_uses_onchain_unlocks_for_circulating(self):
        escrow = {
            "program": "Jupiter Lock",
            "kind": "vesting",
            "decoded": True,
            "account": "escrow-pda",
            "recipient": "team",
            "total": "1000",
            "unlocked": "400",
            "unvested": "600",
            "cancelled": False,
            "source_url": "https://explorer.solana.com/address/escrow-pda?cluster=devnet",
        }
        plan = self.plan(
            [
                {
                    "bucket": "team",
                    "label": "Team",
                    "wallet": "team",
                    "token_account": "escrow-token-account",
                    "amount": "1000",
                }
            ]
        )
        with patch.object(
            verify,
            "_token_account",
            return_value={"found": True, "amount": 1000, "owner": "escrow-pda"},
        ), patch.object(verify.escrows, "detect_escrow", return_value=escrow):
            result = verify.verify_plan(
                plan, chain="devnet", now=self.now, onchain_supply=1000
            )

        bucket = result["buckets"][0]
        self.assertEqual(bucket["status"], "observed_match")
        self.assertEqual(bucket["vested"], "400")
        self.assertEqual(bucket["unvested"], "600")
        self.assertEqual(bucket["vesting_source"], "onchain")
        self.assertTrue(bucket["escrow_backed"])
        self.assertTrue(bucket["recipient_matches"])
        self.assertEqual(result["aggregates"]["locked"], "600")
        self.assertEqual(result["aggregates"]["circulating"], "400")
        self.assertTrue(result["aggregates"]["circulating_complete"])

    def test_recipient_mismatch_blocks_the_circulating_figure(self):
        escrow = {
            "program": "Jupiter Lock",
            "kind": "vesting",
            "decoded": True,
            "account": "escrow-pda",
            "recipient": "someone-else",
            "total": "1000",
            "unlocked": "0",
            "unvested": "1000",
            "cancelled": False,
            "source_url": "",
        }
        plan = self.plan(
            [
                {
                    "bucket": "team",
                    "label": "Team",
                    "wallet": "team",
                    "token_account": "escrow-token-account",
                    "amount": "1000",
                }
            ]
        )
        with patch.object(
            verify,
            "_token_account",
            return_value={"found": True, "amount": 1000, "owner": "escrow-pda"},
        ), patch.object(verify.escrows, "detect_escrow", return_value=escrow):
            result = verify.verify_plan(
                plan, chain="devnet", now=self.now, onchain_supply=1000
            )
        self.assertFalse(result["buckets"][0]["recipient_matches"])
        self.assertFalse(result["aggregates"]["circulating_complete"])
        self.assertIn(
            "recipient does not match",
            " ".join(result["aggregates"]["circulating_reasons"]),
        )

    def test_recognised_but_undecoded_escrow_blocks_completeness(self):
        escrow = {
            "program": "Streamflow (Devnet)",
            "kind": "stream",
            "decoded": False,
            "account": "stream-pda",
            "source_url": "",
        }
        plan = self.plan(
            [
                {
                    "bucket": "team",
                    "label": "Team",
                    "wallet": "team",
                    "token_account": "escrow-token-account",
                    "amount": "1000",
                }
            ]
        )
        with patch.object(
            verify,
            "_token_account",
            return_value={"found": True, "amount": 1000, "owner": "stream-pda"},
        ), patch.object(verify.escrows, "detect_escrow", return_value=escrow):
            result = verify.verify_plan(
                plan, chain="devnet", now=self.now, onchain_supply=1000
            )
        self.assertFalse(result["aggregates"]["circulating_complete"])
        self.assertIn(
            "not decoded",
            " ".join(result["aggregates"]["circulating_reasons"]),
        )
