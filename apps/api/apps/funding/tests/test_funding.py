import datetime as dt
from unittest.mock import patch

from django.conf import settings
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient
from solders.keypair import Keypair

from apps.accounts.models import User, UserRole, Wallet
from apps.common.support import test_redis_url
from apps.funding.models import Campaign, CampaignStatus, Contribution
from apps.launch.models import Launch, LaunchStatus
from apps.milestones.models import Milestone, MilestoneStatus
from apps.projects.models import ApplicationStatus, Project
from apps.reviews.models import Reviewer, ReviewerAssignment

TEST_SETTINGS = dict(
    CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}},
    REDIS_URL=test_redis_url(),
    SIWS_DOMAIN="localhost:3000",
    SIWS_URI="http://localhost:3000",
    SIWS_CHAIN_ID="devnet",
    PROOF_ENGINE_AUTO_VALIDATE=False,
    FUNDING_ENABLED=True,
    FUNDING_FEE_BPS=200,
    FUNDING_FEE_RECIPIENT="FLJpn8DRQmha59NcNu3Sf42JDqUQ5P9L7NonnsbdNUUZ",
    LAUNCH_CLUSTER="devnet",
)


def wallet_address() -> str:
    return str(Keypair().pubkey())


def fake_transaction(*, signers: list[str], account: str) -> dict:
    program_id = settings.PROGRAM_ID
    account_keys = [*signers, account, program_id]
    return {
        "slot": 4242,
        "blockTime": 1_700_000_000,
        "meta": {"err": None},
        "transaction": {
            "message": {
                "accountKeys": account_keys,
                "header": {"numRequiredSignatures": len(signers)},
                "instructions": [
                    {
                        "programIdIndex": len(account_keys) - 1,
                        "accounts": list(range(len(account_keys) - 1)),
                        "data": "3XZZ984toC4WXCLkxBsLimpEGgH75TKXRJnk",
                    }
                ],
            }
        },
    }


@override_settings(**TEST_SETTINGS)
class FundingTests(TestCase):
    def setUp(self):
        cache.clear()
        self.admin = User.objects.create_user(role=UserRole.ADMIN, is_staff=True)
        self.founder = User.objects.create_user(role=UserRole.FOUNDER)
        self.supporter = User.objects.create_user(role=UserRole.FOUNDER)
        self.supporter_two = User.objects.create_user(role=UserRole.FOUNDER)
        self.supporter_three = User.objects.create_user(role=UserRole.FOUNDER)
        self.outsider = User.objects.create_user(role=UserRole.FOUNDER)
        self.admin_wallet = Wallet.objects.create(
            user=self.admin, address=wallet_address(), is_primary=True
        )
        self.founder_wallet = Wallet.objects.create(
            user=self.founder, address=wallet_address(), is_primary=True
        )
        self.supporter_wallet = Wallet.objects.create(
            user=self.supporter, address=wallet_address(), is_primary=True
        )
        self.supporter_two_wallet = Wallet.objects.create(
            user=self.supporter_two, address=wallet_address(), is_primary=True
        )
        self.supporter_three_wallet = Wallet.objects.create(
            user=self.supporter_three, address=wallet_address(), is_primary=True
        )
        self.project = Project.objects.create(
            founder=self.founder,
            name="Orbit Tools",
            slug="orbit-tools",
            description="A project for funding sandbox tests.",
            application_status=ApplicationStatus.APPROVED,
            onchain_project_pda=wallet_address(),
            chain_authority=self.founder_wallet.address,
        )
        self.milestone = Milestone.objects.create(
            project=self.project,
            title="Ship the indexer",
            description="Deliver the indexer.",
            deadline=dt.date.today() + dt.timedelta(days=30),
            required_approvals=2,
            created_by=self.founder,
            onchain_milestone_pda=wallet_address(),
        )
        self.goal = 10_000_000
        self.signature_counter = 0

    def client_for(self, user):
        client = APIClient()
        client.force_authenticate(user=user)
        return client

    def confirm(self, client, intent: dict):
        self.signature_counter += 1
        signature = f"{self.signature_counter:0>88}"
        with patch(
            "apps.chain.services.rpc.get_transaction",
            return_value=fake_transaction(
                signers=[intent["payload"]["signer"]],
                account=intent["payload"]["account"],
            ),
        ):
            response = client.post(
                f"/api/chain/intents/{intent['id']}/confirm/",
                {"signature": signature},
                format="json",
            )
        self.assertEqual(response.status_code, 200, response.content)
        return response

    def create_payload(self, **overrides):
        payload = {
            "title": "Indexer tranche raise",
            "description": "Devnet sandbox campaign.",
            "goal_lamports": self.goal,
            "deadline": (timezone.now() + dt.timedelta(days=7)).isoformat(),
            "tranches": [
                {"milestone_id": str(self.milestone.id), "amount_lamports": self.goal}
            ],
        }
        payload.update(overrides)
        return payload

    def create_confirmed_campaign(self, **overrides) -> Campaign:
        response = self.client_for(self.founder).post(
            f"/api/projects/{self.project.id}/campaigns/",
            self.create_payload(**overrides),
            format="json",
        )
        self.assertEqual(response.status_code, 201, response.content)
        body = response.json()
        self.confirm(self.client_for(self.founder), body["intent"])
        campaign = Campaign.objects.get(pk=body["campaign"]["id"])
        self.assertEqual(campaign.status, CampaignStatus.ACTIVE)
        return campaign

    def contribute(self, amount=4_000_000, user=None):
        user = user or self.supporter
        campaign = Campaign.objects.get()
        response = self.client_for(user).post(
            f"/api/funding/campaigns/{campaign.id}/contribute/",
            {"amount_lamports": amount},
            format="json",
        )
        self.assertEqual(response.status_code, 201, response.content)
        self.confirm(self.client_for(user), response.json()["intent"])
        return response

    def make_reviewer(self, assigned=True, active=True):
        user = User.objects.create_user(role=UserRole.REVIEWER)
        wallet = Wallet.objects.create(
            user=user, address=wallet_address(), is_primary=True
        )
        Reviewer.objects.create(
            user=user,
            wallet_address=wallet.address,
            approved_by=self.admin,
            approved_at=timezone.now(),
            active=active,
        )
        if assigned:
            ReviewerAssignment.objects.create(
                milestone=self.milestone, reviewer=Reviewer.objects.get(user=user), assigned_by=self.admin
            )
        return user

    def test_founder_creates_and_confirms_campaign_with_optional_launch(self):
        launch = Launch.objects.create(
            project=self.project,
            created_by=self.founder,
            status=LaunchStatus.CONFIRMED,
            name="Orbit Token",
            symbol="ORBIT",
            uri="https://example.test/orbit.json",
            creator_wallet=self.founder_wallet.address,
            base_mint=wallet_address(),
            pool_address=wallet_address(),
        )
        response = self.client_for(self.founder).post(
            f"/api/projects/{self.project.id}/campaigns/",
            self.create_payload(launch_id=str(launch.id)),
            format="json",
        )
        self.assertEqual(response.status_code, 201, response.content)
        body = response.json()
        campaign = Campaign.objects.get(pk=body["campaign"]["id"])
        self.assertEqual(campaign.launch_id, launch.id)
        self.assertEqual(campaign.fee_bps, 200)
        self.assertEqual(campaign.fee_recipient, TEST_SETTINGS["FUNDING_FEE_RECIPIENT"])
        self.assertEqual(body["campaign"]["launch"]["symbol"], "ORBIT")
        intent = body["intent"]
        self.assertEqual(intent["payload"]["instruction"], "create_campaign")
        self.assertIn("registry", intent["payload"]["accounts"])
        self.assertEqual(intent["payload"]["args"]["goal_lamports"], self.goal)
        self.assertEqual(intent["payload"]["args"]["tranches"][0]["amount"], self.goal)
        self.confirm(self.client_for(self.founder), intent)
        campaign.refresh_from_db()
        self.assertEqual(campaign.status, CampaignStatus.ACTIVE)
        self.assertTrue(campaign.chain_signature)

    def test_campaign_validation_and_permissions(self):
        response = self.client_for(self.founder).post(
            f"/api/projects/{self.project.id}/campaigns/",
            self.create_payload(goal_lamports=self.goal + 1),
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["error"]["code"], "goal_mismatch")

        response = self.client_for(self.outsider).post(
            f"/api/projects/{self.project.id}/campaigns/",
            self.create_payload(),
            format="json",
        )
        self.assertEqual(response.status_code, 403)

        past = (timezone.now() - dt.timedelta(days=1)).isoformat()
        response = self.client_for(self.founder).post(
            f"/api/projects/{self.project.id}/campaigns/",
            self.create_payload(deadline=past),
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["error"]["code"], "deadline_invalid")

        invalid_launch = self.client_for(self.founder).post(
            f"/api/projects/{self.project.id}/campaigns/",
            self.create_payload(launch_id=str(wallet_address())),
            format="json",
        )
        self.assertEqual(invalid_launch.status_code, 400)

    def test_contributions_accumulate_and_cannot_exceed_goal(self):
        self.create_confirmed_campaign()
        self.contribute(4_000_000)
        contribution = Contribution.objects.get(contributor=self.supporter)
        self.assertEqual(contribution.amount_lamports, 4_000_000)
        self.assertEqual(Campaign.objects.get().total_raised, 4_000_000)

        self.contribute(3_000_000)
        contribution.refresh_from_db()
        self.assertEqual(contribution.amount_lamports, 7_000_000)
        self.assertEqual(Contribution.objects.count(), 1)

        campaign = Campaign.objects.get()
        response = self.client_for(self.supporter).post(
            f"/api/funding/campaigns/{campaign.id}/contribute/",
            {"amount_lamports": 3_000_001},
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["error"]["code"], "goal_exceeded")

    def test_underfunded_release_requires_reviewer_multisig_and_takes_fee(self):
        campaign = self.create_confirmed_campaign()
        # Keep-what-you-raise: 4M raised against a 10M target still releases.
        self.contribute(4_000_000)
        self.milestone.status = MilestoneStatus.VERIFIED
        self.milestone.save(update_fields=["status", "updated_at"])

        reviewer_one = self.make_reviewer()
        reviewer_two = self.make_reviewer()
        reviewer_three = self.make_reviewer(assigned=False)

        release_url = f"/api/funding/campaigns/{campaign.id}/tranches/0/release/"
        approve_url = f"/api/funding/campaigns/{campaign.id}/tranches/0/approve/"

        response = self.client_for(self.founder).post(release_url)
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["error"]["code"], "release_not_approved")

        # Non-assigned reviewer cannot approve.
        response = self.client_for(reviewer_three).post(approve_url)
        self.assertEqual(response.status_code, 403)

        response = self.client_for(reviewer_one).post(approve_url)
        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(response.json()["intent"]["payload"]["instruction"], "approve_release")
        self.confirm(self.client_for(reviewer_one), response.json()["intent"])
        campaign.refresh_from_db()
        self.assertEqual(campaign.tranches.get().release_approvals, 1)

        response = self.client_for(self.founder).post(release_url)
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["error"]["code"], "release_not_approved")

        response = self.client_for(reviewer_two).post(approve_url)
        self.assertEqual(response.status_code, 201, response.content)
        self.confirm(self.client_for(reviewer_two), response.json()["intent"])
        campaign.refresh_from_db()
        self.assertEqual(campaign.tranches.get().release_approvals, 2)
        self.assertFalse(campaign.tranches.get().released)

        response = self.client_for(self.founder).post(release_url)
        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(response.json()["intent"]["payload"]["instruction"], "release_tranche")
        self.assertIn("fee_recipient", response.json()["intent"]["payload"]["accounts"])
        self.confirm(self.client_for(self.founder), response.json()["intent"])
        campaign.refresh_from_db()
        tranche = campaign.tranches.get()
        self.assertTrue(tranche.released)
        self.assertEqual(tranche.released_amount, 4_000_000)
        self.assertEqual(tranche.fee_amount, 80_000)
        self.assertEqual(campaign.total_released, 4_000_000)
        self.assertEqual(campaign.total_fees, 80_000)
        self.assertEqual(campaign.status, CampaignStatus.COMPLETED)

    def test_supporter_vote_opens_refunds_after_rejection(self):
        campaign = self.create_confirmed_campaign()
        self.contribute(4_000_000, self.supporter)
        self.contribute(3_000_000, self.supporter_two)
        self.contribute(3_000_000, self.supporter_three)

        vote_url = f"/api/funding/campaigns/{campaign.id}/tranches/0/vote-refund/"
        # Votes only open while the milestone is Rejected.
        response = self.client_for(self.supporter).post(vote_url)
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["error"]["code"], "milestone_not_rejected")

        self.milestone.status = MilestoneStatus.REJECTED
        self.milestone.save(update_fields=["status", "updated_at"])

        response = self.client_for(self.supporter).post(vote_url)
        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(response.json()["intent"]["payload"]["instruction"], "vote_refund")
        self.confirm(self.client_for(self.supporter), response.json()["intent"])
        campaign.refresh_from_db()
        self.assertEqual(campaign.refund_votes, 4_000_000)
        self.assertEqual(campaign.status, CampaignStatus.ACTIVE)

        duplicate = self.client_for(self.supporter).post(vote_url)
        self.assertEqual(duplicate.status_code, 400)
        self.assertEqual(duplicate.json()["error"]["code"], "already_voted")

        response = self.client_for(self.supporter_two).post(vote_url)
        self.assertEqual(response.status_code, 201, response.content)
        self.confirm(self.client_for(self.supporter_two), response.json()["intent"])
        campaign.refresh_from_db()
        self.assertEqual(campaign.refund_votes, 7_000_000)
        self.assertEqual(campaign.status, CampaignStatus.REFUNDING)
        self.assertEqual(campaign.refund_pool, 10_000_000)

        response = self.client_for(self.supporter).post(
            f"/api/funding/campaigns/{campaign.id}/refund/"
        )
        self.assertEqual(response.status_code, 201, response.content)
        self.confirm(self.client_for(self.supporter), response.json()["intent"])
        contribution = Contribution.objects.get(campaign=campaign, contributor=self.supporter)
        self.assertTrue(contribution.claimed)
        self.assertEqual(contribution.refund_lamports, 4_000_000)

    def test_admin_can_open_refunds_on_rejected_milestone(self):
        campaign = self.create_confirmed_campaign()
        self.contribute(self.goal)
        self.milestone.status = MilestoneStatus.REJECTED
        self.milestone.save(update_fields=["status", "updated_at"])

        url = f"/api/funding/campaigns/{campaign.id}/tranches/0/admin-open-refunds/"
        response = self.client_for(self.founder).post(url)
        self.assertEqual(response.status_code, 403)

        response = self.client_for(self.admin).post(url)
        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(
            response.json()["intent"]["payload"]["instruction"], "admin_open_refunds"
        )
        self.confirm(self.client_for(self.admin), response.json()["intent"])
        campaign.refresh_from_db()
        self.assertEqual(campaign.status, CampaignStatus.REFUNDING)
        self.assertEqual(campaign.refund_pool, self.goal)

        response = self.client_for(self.supporter).post(
            f"/api/funding/campaigns/{campaign.id}/refund/"
        )
        self.assertEqual(response.status_code, 201, response.content)
        self.confirm(self.client_for(self.supporter), response.json()["intent"])
        contribution = Contribution.objects.get(contributor=self.supporter)
        self.assertEqual(contribution.refund_lamports, self.goal)

    def test_public_campaign_detail_and_list(self):
        campaign = self.create_confirmed_campaign()
        self.contribute(4_000_000)

        listing = APIClient().get(f"/api/projects/{self.project.slug}/campaigns/")
        self.assertEqual(listing.status_code, 200, listing.content)
        self.assertEqual(len(listing.json()["results"]), 1)

        detail = APIClient().get(f"/api/funding/campaigns/{campaign.id}/")
        self.assertEqual(detail.status_code, 200, detail.content)
        body = detail.json()
        self.assertEqual(body["total_raised"], 4_000_000)
        self.assertEqual(body["fee_bps"], 200)
        self.assertEqual(body["data_origin"], "devnet")
        self.assertEqual(body["tranches"][0]["milestone"]["id"], str(self.milestone.id))
        self.assertIsNone(body["my_contribution"])

    def test_public_campaign_index_lists_active_campaigns(self):
        self.create_confirmed_campaign()
        response = APIClient().get("/api/campaigns/")
        self.assertEqual(response.status_code, 200, response.content)
        body = response.json()
        self.assertEqual(len(body["results"]), 1)
        self.assertEqual(body["results"][0]["project"]["slug"], self.project.slug)
        self.assertEqual(body["results"][0]["fee_bps"], 200)

    @override_settings(FUNDING_ENABLED=False)
    def test_sandbox_can_be_disabled(self):
        response = self.client_for(self.founder).post(
            f"/api/projects/{self.project.id}/campaigns/",
            self.create_payload(),
            format="json",
        )
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["error"]["code"], "funding_disabled")
