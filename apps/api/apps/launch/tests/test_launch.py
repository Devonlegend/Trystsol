from unittest.mock import patch

from django.test import TestCase, override_settings
from rest_framework.test import APIClient
from solders.keypair import Keypair

from apps.accounts.models import User, UserRole, Wallet
from apps.launch import bridge, services
from apps.launch.models import Launch, LaunchStatus
from apps.launch.providers import LaunchProviderError
from apps.launch.providers.meteora_dbc import MeteoraDBCProvider
from apps.launch.providers.mock import MOCK_SIGNATURE, MOCK_UNSIGNED
from apps.projects.models import ApplicationStatus, Project


def _wallet() -> str:
    return str(Keypair().pubkey())


class LaunchTestBase(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(role=UserRole.ADMIN, display_name="Admin")
        self.founder = User.objects.create_user(
            role=UserRole.FOUNDER, display_name="Founder"
        )
        self.outsider = User.objects.create_user(
            role=UserRole.FOUNDER, display_name="Outsider"
        )
        self.founder_wallet = _wallet()
        Wallet.objects.create(
            user=self.founder, address=self.founder_wallet, is_primary=True
        )
        self.project = Project.objects.create(
            founder=self.founder,
            name="Orbit Tools",
            slug="orbit-tools",
            description="A project for launch adapter tests.",
            application_status=ApplicationStatus.APPROVED,
        )
        self.base_mint = _wallet()

    def _client(self, user):
        client = APIClient()
        client.force_authenticate(user=user)
        return client

    def _create_payload(self):
        return {
            "name": "Orbit Token",
            "symbol": "ORBIT",
            "uri": "https://example.test/orbit.json",
            "description": "A test token launch.",
            "base_mint": self.base_mint,
        }

    def _create_launch(self) -> Launch:
        return services.create_launch(
            self.project,
            self.founder,
            {
                "name": "Orbit Token",
                "symbol": "ORBIT",
                "uri": "https://example.test/orbit.json",
                "base_mint": self.base_mint,
            },
        )


@override_settings(LAUNCH_PROVIDER="mock", LAUNCH_CLUSTER="devnet")
class MockLaunchApiTests(LaunchTestBase):
    def test_founder_creates_a_launch(self):
        response = self._client(self.founder).post(
            f"/api/projects/{self.project.id}/launches/",
            self._create_payload(),
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        body = response.json()
        self.assertEqual(body["provider"], "mock")
        self.assertEqual(body["status"], "draft")
        self.assertEqual(body["creator_wallet"], self.founder_wallet)
        self.assertEqual(body["base_mint"], self.base_mint)

    def test_create_without_uri_generates_public_metadata_json(self):
        self.project.website = "https://orbit.example"
        self.project.save(update_fields=["website", "updated_at"])
        payload = self._create_payload()
        payload.pop("uri")
        payload["description"] = "A token created without a metadata URL."
        response = self._client(self.founder).post(
            f"/api/projects/{self.project.id}/launches/",
            payload,
            format="json",
        )
        self.assertEqual(response.status_code, 201, response.content)
        body = response.json()
        expected = f"http://testserver/api/launches/{body['id']}/metadata.json"
        self.assertEqual(body["uri"], expected)

        metadata = APIClient().get(f"/api/launches/{body['id']}/metadata.json")
        self.assertEqual(metadata.status_code, 200, metadata.content)
        data = metadata.json()
        self.assertEqual(data["name"], "Orbit Token")
        self.assertEqual(data["symbol"], "ORBIT")
        self.assertEqual(data["description"], "A token created without a metadata URL.")
        self.assertEqual(data["external_url"], "https://orbit.example")
        self.assertEqual(data["properties"]["cluster"], "devnet")

    def test_create_with_explicit_uri_preserves_it(self):
        response = self._client(self.founder).post(
            f"/api/projects/{self.project.id}/launches/",
            self._create_payload(),
            format="json",
        )
        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(response.json()["uri"], "https://example.test/orbit.json")

    def test_metadata_uri_falls_back_to_public_api_base_url(self):
        from django.test import override_settings

        with override_settings(PUBLIC_API_BASE_URL="https://api.trystsol.example"):
            response = self._client(self.founder).post(
                f"/api/projects/{self.project.id}/launches/",
                {**self._create_payload(), "uri": ""},
                format="json",
            )
        self.assertEqual(response.status_code, 201, response.content)
        body = response.json()
        self.assertEqual(
            body["uri"],
            f"https://api.trystsol.example/api/launches/{body['id']}/metadata.json",
        )

    def test_build_returns_an_unsigned_transaction(self):
        launch = self._create_launch()
        response = self._client(self.founder).post(
            f"/api/launches/{launch.id}/build/", {}, format="json"
        )
        self.assertEqual(response.status_code, 201)
        body = response.json()
        self.assertEqual(body["status"], LaunchStatus.AWAITING_SIGNATURE)
        self.assertEqual(body["unsigned_transaction"], MOCK_UNSIGNED)
        self.assertIn(self.founder_wallet, body["required_signers"])
        self.assertTrue(body["pool_address"].startswith("mock-pool-"))

    def test_submit_confirms_the_launch(self):
        launch = self._create_launch()
        self._client(self.founder).post(
            f"/api/launches/{launch.id}/build/", {}, format="json"
        )
        response = self._client(self.founder).post(
            f"/api/launches/{launch.id}/submit/",
            {"signed_transactions": ["bW9jaw=="]},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["status"], LaunchStatus.CONFIRMED)
        self.assertIn(MOCK_SIGNATURE, body["signatures"])

    def test_submit_links_the_devnet_mint_to_the_project(self):
        self.project.token_mint = "mainnet-mint-not-real"
        self.project.save(update_fields=["token_mint", "updated_at"])
        launch = self._create_launch()
        self._client(self.founder).post(
            f"/api/launches/{launch.id}/build/", {}, format="json"
        )
        self._client(self.founder).post(
            f"/api/launches/{launch.id}/submit/",
            {"signed_transactions": ["bW9jaw=="]},
            format="json",
        )
        self.project.refresh_from_db()
        self.assertEqual(self.project.devnet_token_mint, self.base_mint)
        self.assertEqual(self.project.token_mint, "mainnet-mint-not-real")

    def test_status_refresh_links_the_devnet_mint_to_the_project(self):
        launch = self._create_launch()
        self._client(self.founder).post(
            f"/api/launches/{launch.id}/build/", {}, format="json"
        )
        self._client(self.founder).get(f"/api/launches/{launch.id}/status/")
        self.project.refresh_from_db()
        self.assertEqual(self.project.devnet_token_mint, self.base_mint)

    def test_project_payload_exposes_the_confirmed_launch(self):
        from apps.projects.services import public_project_payload

        launch = self._create_launch()
        self._client(self.founder).post(
            f"/api/launches/{launch.id}/build/", {}, format="json"
        )
        self._client(self.founder).post(
            f"/api/launches/{launch.id}/submit/",
            {"signed_transactions": ["bW9jaw=="]},
            format="json",
        )
        self.project.refresh_from_db()
        payload = public_project_payload(self.project)
        self.assertEqual(payload["devnet_token_mint"], self.base_mint)
        self.assertEqual(payload["devnet_launch"]["base_mint"], self.base_mint)
        self.assertEqual(payload["devnet_launch"]["status"], "confirmed")
        self.assertEqual(
            payload["devnet_launch"]["total_supply"], "1000000000000000"
        )

    def test_status_refresh_marks_found_pool_confirmed(self):
        launch = self._create_launch()
        self._client(self.founder).post(
            f"/api/launches/{launch.id}/build/", {}, format="json"
        )
        response = self._client(self.founder).get(
            f"/api/launches/{launch.id}/status/"
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], LaunchStatus.CONFIRMED)

    def test_outsider_cannot_read_or_build(self):
        launch = self._create_launch()
        client = self._client(self.outsider)
        self.assertEqual(
            client.get(f"/api/launches/{launch.id}/").status_code, 403
        )
        self.assertEqual(
            client.post(f"/api/launches/{launch.id}/build/", {}, format="json").status_code,
            403,
        )

    def test_invalid_symbol_and_uri_are_rejected(self):
        payload = self._create_payload()
        payload["symbol"] = "bad symbol"
        payload["uri"] = "not-a-url"
        response = self._client(self.founder).post(
            f"/api/projects/{self.project.id}/launches/",
            payload,
            format="json",
        )
        self.assertEqual(response.status_code, 400)

    def test_unapproved_project_cannot_launch(self):
        self.project.application_status = ApplicationStatus.DRAFT
        self.project.save(update_fields=["application_status", "updated_at"])
        response = self._client(self.founder).post(
            f"/api/projects/{self.project.id}/launches/",
            self._create_payload(),
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["error"]["code"], "project_not_approved")

    @override_settings(DJANGO_ENV="production")
    def test_mock_provider_is_disabled_in_production(self):
        from apps.launch.providers import get_provider

        with self.assertRaises(LaunchProviderError) as ctx:
            get_provider("mock")
        self.assertEqual(ctx.exception.code, "provider_disabled")

    def test_submit_requires_a_built_launch(self):
        launch = self._create_launch()
        response = self._client(self.founder).post(
            f"/api/launches/{launch.id}/submit/",
            {"signed_transactions": ["bW9jaw=="]},
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["error"]["code"], "invalid_state")


@override_settings(
    LAUNCH_PROVIDER="meteora_dbc",
    LAUNCH_CLUSTER="devnet",
    LAUNCH_RPC_URL="https://api.devnet.solana.com",
    DBC_POOL_CONFIG="config-address",
    LAUNCH_BRIDGE_URL="http://bridge.local",
)
class MeteoraDBCProviderTests(LaunchTestBase):
    def _launch(self) -> Launch:
        return Launch.objects.create(
            project=self.project,
            created_by=self.founder,
            provider="meteora_dbc",
            cluster="devnet",
            name="Orbit Token",
            symbol="ORBIT",
            uri="https://example.test/orbit.json",
            creator_wallet=self.founder_wallet,
            base_mint=self.base_mint,
            config_address="config-address",
        )

    def test_build_maps_the_bridge_payload(self):
        launch = self._launch()
        bridge_payload = {
            "provider": "meteora_dbc",
            "cluster": "devnet",
            "config": "config-address",
            "baseMint": self.base_mint,
            "pool": "pool-address",
            "transaction": "dHg=",
            "blockhash": "blockhash",
            "lastValidBlockHeight": 123,
            "requiredSigners": [self.founder_wallet, self.base_mint],
        }
        with patch(
            "apps.launch.providers.meteora_dbc.bridge.run", return_value=bridge_payload
        ) as run:
            result = MeteoraDBCProvider().build(launch)

        run.assert_called_once()
        self.assertEqual(result.unsigned_transaction, "dHg=")
        self.assertEqual(result.pool_address, "pool-address")
        self.assertEqual(result.last_valid_block_height, 123)
        self.assertEqual(result.required_signers, [self.founder_wallet, self.base_mint])

    def test_build_requires_a_pool_config(self):
        launch = self._launch()
        launch.config_address = ""
        with override_settings(DBC_POOL_CONFIG=""):
            with self.assertRaises(LaunchProviderError) as ctx:
                MeteoraDBCProvider().build(launch)
        self.assertEqual(ctx.exception.code, "config_missing")

    def test_build_requires_a_base_mint(self):
        launch = self._launch()
        launch.base_mint = ""
        with self.assertRaises(LaunchProviderError) as ctx:
            MeteoraDBCProvider().build(launch)
        self.assertEqual(ctx.exception.code, "base_mint_required")

    def test_submit_sends_signed_transactions(self):
        launch = self._launch()
        launch.blockhash = "blockhash"
        launch.last_valid_block_height = 123
        with patch(
            "apps.launch.providers.meteora_dbc.bridge.run",
            return_value={"signature": "sig", "slot": 42},
        ) as run:
            result = MeteoraDBCProvider().submit(launch, ["c2lnbmVk"])
        self.assertEqual(result.signatures, ["sig"])
        self.assertEqual(result.slot, 42)
        self.assertEqual(run.call_args.args[0], "send")

    def test_bridge_errors_become_provider_errors(self):
        launch = self._launch()
        with patch(
            "apps.launch.providers.meteora_dbc.bridge.run",
            side_effect=bridge.BridgeError("bridge down", "launch_bridge_unreachable"),
        ):
            with self.assertRaises(LaunchProviderError) as ctx:
                MeteoraDBCProvider().build(launch)
        self.assertEqual(ctx.exception.code, "launch_bridge_unreachable")
        self.assertEqual(ctx.exception.http_status, 502)


class BridgeHttpTests(TestCase):
    @override_settings(LAUNCH_BRIDGE_URL="http://bridge.local", LAUNCH_BRIDGE_TIMEOUT=5)
    def test_http_bridge_posts_json(self):
        class Response:
            status_code = 200
            text = ""

            @staticmethod
            def json():
                return {"provider": "meteora_dbc"}

        with patch("apps.launch.bridge.httpx.post", return_value=Response()) as post:
            data = bridge.run("capabilities", {"x": 1})

        self.assertEqual(data["provider"], "meteora_dbc")
        post.assert_called_once()
        self.assertEqual(post.call_args.args[0], "http://bridge.local/capabilities")
        self.assertEqual(post.call_args.kwargs["json"], {"x": 1})
