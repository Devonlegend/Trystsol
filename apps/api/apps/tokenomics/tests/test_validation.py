from django.test import SimpleTestCase

from apps.tokenomics.validation import PlanValidationError, validate_plan

WALLET = "9xQeWvG816bUx9EPjHmaT23yvVM2ZWbrrpZb9PusVFin"
OTHER = "So11111111111111111111111111111111111111112"


class PlanValidationTests(SimpleTestCase):
    def test_bucket_amounts_must_match_supply(self):
        with self.assertRaises(PlanValidationError):
            validate_plan(
                total_supply="1000",
                buckets=[{"bucket": "team", "label": "Team", "amount": "900"}],
            )

    def test_duplicate_addresses_are_rejected(self):
        with self.assertRaises(PlanValidationError):
            validate_plan(
                total_supply="1000",
                buckets=[
                    {"bucket": "team", "label": "Team", "wallet": WALLET, "amount": "500"},
                    {
                        "bucket": "treasury",
                        "label": "Treasury",
                        "wallet": WALLET,
                        "amount": "500",
                    },
                ],
            )

    def test_wallet_and_token_account_are_both_allowed(self):
        _, buckets = validate_plan(
            total_supply="1000",
            buckets=[
                {
                    "bucket": "team",
                    "label": "Team",
                    "wallet": WALLET,
                    "token_account": OTHER,
                    "amount": "1000",
                }
            ],
        )
        self.assertEqual(buckets[0]["wallet"], WALLET)
        self.assertEqual(buckets[0]["token_account"], OTHER)

    def test_vesting_is_normalized(self):
        supply, buckets = validate_plan(
            total_supply="1000",
            buckets=[
                {
                    "bucket": "team",
                    "label": "Team",
                    "wallet": WALLET,
                    "amount": "1000",
                    "vesting": {
                        "start": "2026-01-01",
                        "cliff_days": 30,
                        "duration_days": 365,
                    },
                }
            ],
        )
        self.assertEqual(supply, "1000")
        self.assertEqual(buckets[0]["vesting"]["cliff_days"], 30)

    def test_cliff_longer_than_duration_is_rejected(self):
        with self.assertRaises(PlanValidationError):
            validate_plan(
                total_supply="1000",
                buckets=[
                    {
                        "bucket": "team",
                        "label": "Team",
                        "amount": "1000",
                        "vesting": {
                            "start": "2026-01-01",
                            "cliff_days": 400,
                            "duration_days": 365,
                        },
                    }
                ],
            )

    def test_non_numeric_amount_is_rejected(self):
        with self.assertRaises(PlanValidationError):
            validate_plan(
                total_supply="1000",
                buckets=[{"bucket": "team", "label": "Team", "amount": "1e3"}],
            )
