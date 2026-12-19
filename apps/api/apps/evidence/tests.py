import datetime as dt
import hashlib
import io
import shutil
import tempfile
from unittest.mock import patch

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient
from solders.keypair import Keypair

from apps.accounts.models import User, UserRole, Wallet
from apps.evidence.models import Evidence, EvidenceUpload, EvidenceType, default_evidence_type
from apps.milestones.models import Milestone, MilestoneStatus
from apps.milestones.serializers import EvidenceInputSerializer
from apps.projects.models import ApplicationStatus, Project
from apps.proof_engine import services as proof_services
from apps.reviews.models import Reviewer, ReviewerAssignment


def _evidence(**overrides):
    data = {
        "kind": "repo",
        "uri": "https://github.com/example/orbit",
        "sha256": "a" * 64,
    }
    data.update(overrides)
    return data


def _pdf_bytes() -> bytes:
    from pypdf import PdfWriter

    writer = PdfWriter()
    writer.add_blank_page(width=72, height=72)
    buffer = io.BytesIO()
    writer.write(buffer)
    return buffer.getvalue()


class EvidenceTypeTests(SimpleTestCase):
    def test_default_type_for_storage_kinds(self):
        self.assertEqual(
            default_evidence_type("repo"), EvidenceType.GITHUB_REPOSITORY
        )
        self.assertEqual(
            default_evidence_type("document"), EvidenceType.TECHNICAL_DOCUMENTATION
        )
        self.assertEqual(default_evidence_type("url"), EvidenceType.OTHER)
        self.assertEqual(default_evidence_type("file"), EvidenceType.OTHER)

    def test_serializer_derives_type_from_kind(self):
        serializer = EvidenceInputSerializer(data=_evidence())
        self.assertTrue(serializer.is_valid(), serializer.errors)
        self.assertEqual(
            serializer.validated_data["evidence_type"],
            EvidenceType.GITHUB_REPOSITORY,
        )

    def test_serializer_accepts_an_explicit_type(self):
        serializer = EvidenceInputSerializer(
            data=_evidence(
                kind="url",
                evidence_type=EvidenceType.SOLANA_TRANSACTION,
                uri="https://explorer.solana.com/tx/abc",
            )
        )
        self.assertTrue(serializer.is_valid(), serializer.errors)
        self.assertEqual(
            serializer.validated_data["evidence_type"],
            EvidenceType.SOLANA_TRANSACTION,
        )

    def test_serializer_rejects_an_unknown_type(self):
        serializer = EvidenceInputSerializer(
            data=_evidence(evidence_type="not_a_real_type")
        )
        self.assertFalse(serializer.is_valid())
        self.assertIn("evidence_type", serializer.errors)

    def test_serializer_rejects_a_non_http_uri(self):
        serializer = EvidenceInputSerializer(
            data=_evidence(uri="javascript:alert(1)")
        )
        self.assertFalse(serializer.is_valid())
        self.assertIn("uri", serializer.errors)

    def test_serializer_accepts_an_upload_reference(self):
        upload_id = "12345678-1234-5678-1234-567812345678"
        serializer = EvidenceInputSerializer(
            data={"kind": "file", "upload_id": upload_id}
        )
        self.assertTrue(serializer.is_valid(), serializer.errors)
        self.assertEqual(str(serializer.validated_data["upload_id"]), upload_id)

    def test_serializer_requires_upload_or_uri_and_hash(self):
        serializer = EvidenceInputSerializer(data={"kind": "file"})
        self.assertFalse(serializer.is_valid())


@override_settings(PROOF_ENGINE_AUTO_VALIDATE=False)
class EvidenceUploadTests(TestCase):
    def setUp(self):
        self.tempdir = tempfile.mkdtemp()
        self.media_override = override_settings(MEDIA_ROOT=self.tempdir)
        self.media_override.enable()
        self.addCleanup(self.media_override.disable)
        self.addCleanup(shutil.rmtree, self.tempdir, ignore_errors=True)

        self.founder = User.objects.create_user(role=UserRole.FOUNDER)
        self.other_founder = User.objects.create_user(role=UserRole.FOUNDER)
        self.admin = User.objects.create_user(role=UserRole.ADMIN)
        self.reviewer_user = User.objects.create_user(role=UserRole.REVIEWER)
        self.founder_wallet = Wallet.objects.create(
            user=self.founder, address=str(Keypair().pubkey()), is_primary=True
        )
        self.reviewer_wallet = Wallet.objects.create(
            user=self.reviewer_user, address=str(Keypair().pubkey()), is_primary=True
        )
        self.project = Project.objects.create(
            founder=self.founder,
            name="Orbit Tools",
            slug="orbit-tools-upload",
            description="Upload tests project.",
            application_status=ApplicationStatus.APPROVED,
            onchain_project_pda="ProjectPda1111111111111111111111111111111111",
            chain_authority=self.founder_wallet.address,
        )
        self.milestone = Milestone.objects.create(
            project=self.project,
            title="Devnet launch evidence",
            description="Upload a real evidence document for review.",
            deadline=dt.date.today() + dt.timedelta(days=14),
            status=MilestoneStatus.DRAFT,
            required_approvals=2,
            criteria_hash=b"c" * 32,
            criteria_uri="https://example.test/criteria",
            created_by=self.founder,
            onchain_milestone_pda="MilestonePda11111111111111111111111111111111",
        )
        self.reviewer = Reviewer.objects.create(
            user=self.reviewer_user,
            wallet_address=self.reviewer_wallet.address,
            approved_by=self.admin,
            approved_at=timezone.now(),
            active=True,
            onchain_reviewer_pda="ReviewerPda111111111111111111111111111111111",
        )
        ReviewerAssignment.objects.create(
            milestone=self.milestone,
            reviewer=self.reviewer,
            assigned_by=self.admin,
        )

    def _client(self, user=None) -> APIClient:
        client = APIClient()
        if user is not None:
            client.force_authenticate(user=user)
        return client

    def _upload(self, *, user=None, content=None, filename="audit-report.pdf", evidence_type="audit_report"):
        content = content if content is not None else _pdf_bytes()
        uploaded = SimpleUploadedFile(filename, content, content_type="application/pdf")
        payload = {"file": uploaded}
        if evidence_type:
            payload["evidence_type"] = evidence_type
        return self._client(user or self.founder).post(
            f"/api/evidence/milestones/{self.milestone.id}/upload/",
            payload,
            format="multipart",
        )

    def test_founder_uploads_pdf_and_hash_is_computed_server_side(self):
        content = _pdf_bytes()
        response = self._upload(content=content)
        self.assertEqual(response.status_code, 201, response.content)
        payload = response.json()["upload"]
        self.assertEqual(payload["sha256"], hashlib.sha256(content).hexdigest())
        self.assertEqual(payload["content_type"], "application/pdf")
        self.assertEqual(payload["size_bytes"], len(content))
        self.assertEqual(payload["evidence_type"], "audit_report")
        self.assertEqual(payload["original_filename"], "audit-report.pdf")
        self.assertTrue(payload["uri"].startswith("http://testserver/api/evidence/u/"))
        upload = EvidenceUpload.objects.get(pk=payload["id"])
        self.assertTrue(upload.file.name.startswith("evidence/"))
        self.assertTrue(upload.file.name.endswith(".pdf"))

        # Bearer-less anonymous access to a staged upload is denied.
        self.assertEqual(
            self._client().get(f"/api/evidence/u/{upload.id}/").status_code, 403
        )
        # Another founder cannot read it either.
        self.assertEqual(
            self._client(self.other_founder).get(f"/api/evidence/u/{upload.id}/").status_code,
            403,
        )
        # The uploader can preview it before submission.
        preview = self._client(self.founder).get(f"/api/evidence/u/{upload.id}/")
        self.assertEqual(preview.status_code, 200)
        self.assertEqual(preview["X-Content-Type-Options"], "nosniff")
        self.assertEqual(b"".join(preview.streaming_content), content)

    def test_non_founder_cannot_upload(self):
        response = self._upload(user=self.other_founder)
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["error"]["code"], "forbidden")

    def test_upload_requires_file_and_rejects_unsupported_content(self):
        missing = self._client(self.founder).post(
            f"/api/evidence/milestones/{self.milestone.id}/upload/",
            {},
            format="multipart",
        )
        self.assertEqual(missing.status_code, 400)
        self.assertEqual(missing.json()["error"]["code"], "file_required")

        bad = self._upload(
            content=b"\x7fELF\x02\x01\x01\x00" + b"\x00" * 32,
            filename="tool.bin",
            evidence_type="",
        )
        self.assertEqual(bad.status_code, 400)
        self.assertEqual(bad.json()["error"]["code"], "unsupported_file_type")

    def test_upload_rejects_mismatched_type_and_oversize_file(self):
        mismatch = self._upload(evidence_type="image")
        self.assertEqual(mismatch.status_code, 400)
        self.assertEqual(mismatch.json()["error"]["code"], "content_type_mismatch")

        with patch("apps.evidence.uploads.MAX_EVIDENCE_BYTES", 10):
            oversize = self._upload()
        self.assertEqual(oversize.status_code, 400)
        self.assertEqual(oversize.json()["error"]["code"], "file_too_large")

    def test_submit_with_upload_creates_evidence_and_public_file(self):
        uploaded_response = self._upload()
        self.assertEqual(uploaded_response.status_code, 201, uploaded_response.content)
        upload_id = uploaded_response.json()["upload"]["id"]

        submitted = self._client(self.founder).post(
            f"/api/milestones/{self.milestone.id}/submit/",
            {"evidence": [{"kind": "file", "upload_id": upload_id}]},
            format="json",
        )
        self.assertEqual(submitted.status_code, 201, submitted.content)
        intent = submitted.json()["intent"]
        internal = intent["payload"]["internal"]
        primary = internal["evidence"][0]
        self.assertEqual(primary["upload_id"], upload_id)
        self.assertEqual(primary["kind"], "file")
        self.assertEqual(primary["evidence_type"], "audit_report")
        self.assertEqual(primary["content_type"], "application/pdf")
        self.assertLessEqual(len(primary["uri"].encode("utf-8")), 128)

        # Confirm the on-chain intent with a mocked RPC transaction.
        founder_wallet = self.founder_wallet.address
        account = self.milestone.onchain_milestone_pda
        from django.conf import settings

        program_id = settings.PROGRAM_ID
        account_keys = [founder_wallet, account, program_id]
        fake_tx = {
            "slot": 4242,
            "blockTime": 1_700_000_000,
            "meta": {"err": None},
            "transaction": {
                "message": {
                    "accountKeys": account_keys,
                    "header": {"numRequiredSignatures": 1},
                    "instructions": [
                        {
                            "programIdIndex": 2,
                            "accounts": [0, 1],
                            "data": "3XZZ984toC4WXCLkxBsLimpEGgH75TKXRJnk",
                        }
                    ],
                }
            },
        }
        with patch("apps.chain.services.rpc.get_transaction", return_value=fake_tx):
            confirmed = self._client(self.founder).post(
                f"/api/chain/intents/{intent['id']}/confirm/",
                {"signature": "5" * 88},
                format="json",
            )
        self.assertEqual(confirmed.status_code, 200, confirmed.content)
        self.milestone.refresh_from_db()
        self.assertEqual(self.milestone.status, MilestoneStatus.SUBMITTED)
        evidence = Evidence.objects.get(submission__milestone=self.milestone)
        self.assertEqual(str(evidence.upload_id), upload_id)
        self.assertEqual(evidence.kind, "file")
        self.assertEqual(evidence.evidence_type, "audit_report")

        # Once attached to a confirmed submission the file is public.
        public = self._client().get(f"/api/evidence/u/{upload_id}/")
        self.assertEqual(public.status_code, 200)
        self.assertEqual(b"".join(public.streaming_content), _pdf_bytes())

        validation = proof_services.run_validation(evidence)
        self.assertIsNotNone(validation)
        self.assertEqual(validation.validator, "document")
        self.assertNotEqual(validation.status, "failed", validation.checks)
        self.assertIn("pdf_signature", {check["key"] for check in validation.checks})
        self.assertEqual(validation.raw["page_count"], 1)
        self.assertEqual(validation.source, "TrystSol stored evidence")

    def test_upload_cannot_be_attached_twice(self):
        first = self._upload()
        upload_id = first.json()["upload"]["id"]
        submitted = self._client(self.founder).post(
            f"/api/milestones/{self.milestone.id}/submit/",
            {"evidence": [{"kind": "file", "upload_id": upload_id}]},
            format="json",
        )
        self.assertEqual(submitted.status_code, 201, submitted.content)
        # Simulate the first attachment directly to test the reuse guard.
        EvidenceUpload.objects.get(pk=upload_id)
        submission = self.milestone.submissions.create(
            round=1,
            evidence_hash=b"e" * 32,
            evidence_uri="https://example.test/evidence",
            criteria_hash=b"c" * 32,
            criteria_uri="https://example.test/criteria",
            submitted_by=self.founder,
        )
        Evidence.objects.create(
            submission=submission,
            upload_id=upload_id,
            kind="file",
            evidence_type="audit_report",
            uri="https://example.test/evidence",
            sha256=b"a" * 32,
        )
        reused = self._client(self.founder).post(
            f"/api/milestones/{self.milestone.id}/submit/",
            {"evidence": [{"kind": "file", "upload_id": upload_id}]},
            format="json",
        )
        self.assertEqual(reused.status_code, 400)
