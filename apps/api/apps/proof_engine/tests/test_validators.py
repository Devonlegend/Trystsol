import datetime as dt
import hashlib
import io
from types import SimpleNamespace
from unittest.mock import patch

from django.test import SimpleTestCase

from apps.integrations import github
from apps.proof_engine.http import FetchError, FetchResponse
from apps.proof_engine.validators import deployment, document, github as github_validator
from apps.proof_engine.validators import solana as solana_validator
from apps.proof_engine.validators.base import ValidationResult, failed, passed, skipped


def _evidence(uri, evidence_type, *, sha256=b"a" * 32, submission=None):
    return SimpleNamespace(
        uri=uri,
        evidence_type=evidence_type,
        sha256=sha256,
        submission=submission,
    )


class StatusTests(SimpleTestCase):
    def test_status_precedence(self):
        self.assertEqual(
            ValidationResult(validator="github", checks=[passed("a", "A")]).status,
            "passed",
        )
        self.assertEqual(
            ValidationResult(
                validator="github", checks=[passed("a", "A"), failed("b", "B")]
            ).status,
            "failed",
        )
        self.assertEqual(
            ValidationResult(
                validator="github", checks=[passed("a", "A"), skipped("b", "B")]
            ).status,
            "inconclusive",
        )
        self.assertEqual(
            ValidationResult(validator="github", checks=[]).status, "skipped"
        )


class GitHubValidatorTests(SimpleTestCase):
    def test_repo_evidence_passes_objective_checks(self):
        evidence = _evidence("https://github.com/example/orbit", "github_repository")
        with patch.object(
            github,
            "fetch_repo",
            return_value={
                "full_name": "example/orbit",
                "default_branch": "main",
                "visibility": "public",
                "archived": False,
            },
        ):
            result = github_validator.validate(evidence)
        self.assertEqual(result.status, "passed")
        self.assertEqual(result.source, "GitHub REST API")

    def test_declared_type_must_match_url(self):
        evidence = _evidence("https://github.com/example/orbit", "github_commit")
        result = github_validator.validate(evidence)
        self.assertEqual(result.status, "failed")
        self.assertEqual(result.checks[0].key, "url_type")

    def test_missing_commit_fails(self):
        evidence = _evidence(
            "https://github.com/example/orbit/commit/abc123", "github_commit"
        )
        with patch.object(github, "fetch_commit", side_effect=github.GitHubNotFound()):
            result = github_validator.validate(evidence)
        self.assertEqual(result.status, "failed")
        self.assertEqual(result.checks[0].key, "exists")

    def test_commit_after_submission_fails(self):
        submitted = dt.datetime(2026, 11, 1, tzinfo=dt.timezone.utc)
        evidence = _evidence(
            "https://github.com/example/orbit/commit/abc123",
            "github_commit",
            submission=SimpleNamespace(submitted_at=submitted),
        )
        with patch.object(
            github,
            "fetch_commit",
            return_value={
                "sha": "abc123",
                "message": "work",
                "committed_at": "2026-11-02T00:00:00Z",
            },
        ):
            result = github_validator.validate(evidence)
        self.assertEqual(result.status, "failed")
        self.assertIn("before_submission", {check.key for check in result.checks})

    def test_draft_release_fails(self):
        evidence = _evidence(
            "https://github.com/example/orbit/releases/tag/v1.0.0",
            "github_release",
        )
        with patch.object(
            github,
            "fetch_release",
            return_value={
                "tag_name": "v1.0.0",
                "draft": True,
                "prerelease": False,
                "published_at": None,
            },
        ):
            result = github_validator.validate(evidence)
        self.assertEqual(result.status, "failed")

    def test_failed_actions_run_fails(self):
        evidence = _evidence(
            "https://github.com/example/orbit/actions/runs/123",
            "github_actions",
        )
        with patch.object(
            github,
            "fetch_workflow_run",
            return_value={
                "id": 123,
                "status": "completed",
                "conclusion": "failure",
                "head_sha": "abc",
            },
        ):
            result = github_validator.validate(evidence)
        self.assertEqual(result.status, "failed")


class SolanaValidatorTests(SimpleTestCase):
    def test_successful_transaction_passes(self):
        evidence = _evidence(
            "https://explorer.solana.com/tx/" + "a" * 64, "solana_transaction"
        )
        with patch.object(
            solana_validator.rpc,
            "get_transaction",
            return_value={
                "slot": 1,
                "blockTime": 1_700_000_000,
                "meta": {"err": None, "fee": 5000},
                "transaction": {
                    "message": {
                        "header": {"numRequiredSignatures": 1},
                        "accountKeys": ["a" * 64],
                    }
                },
            },
        ):
            result = solana_validator.validate(evidence)
        self.assertEqual(result.status, "passed")
        self.assertEqual(result.validator, "solana")

    def test_failed_transaction_fails(self):
        evidence = _evidence("a" * 64, "solana_transaction")
        with patch.object(
            solana_validator.rpc,
            "get_transaction",
            return_value={
                "slot": 1,
                "blockTime": 1_700_000_000,
                "meta": {"err": {"InstructionError": [0, "Custom"]}, "fee": 5000},
                "transaction": {
                    "message": {
                        "header": {"numRequiredSignatures": 1},
                        "accountKeys": ["a" * 64],
                    }
                },
            },
        ):
            result = solana_validator.validate(evidence)
        self.assertEqual(result.status, "failed")

    def test_non_executable_account_fails(self):
        evidence = _evidence("4Nd1mBQtrMJVYVfKf2PJy9NZUZdTAsp7D4xWLs4gDB4T", "solana_program_id")
        with patch.object(
            solana_validator.rpc,
            "get_account_info",
            return_value={
                "executable": False,
                "owner": "11111111111111111111111111111111",
                "lamports": 1,
                "data": ["", "base64"],
                "space": 0,
            },
        ):
            result = solana_validator.validate(evidence)
        self.assertEqual(result.status, "failed")


class DocumentValidatorTests(SimpleTestCase):
    def _pdf(self) -> bytes:
        from pypdf import PdfWriter

        writer = PdfWriter()
        writer.add_blank_page(width=72, height=72)
        buffer = io.BytesIO()
        writer.write(buffer)
        return buffer.getvalue()

    def test_pdf_hash_and_pages(self):
        content = self._pdf()
        evidence = _evidence(
            "https://example.com/report.pdf",
            "pdf",
            sha256=hashlib.sha256(content).digest(),
        )
        with patch.object(
            document,
            "safe_get",
            return_value=FetchResponse(
                url=evidence.uri,
                status_code=200,
                content_type="application/pdf",
                content=content,
                headers={},
            ),
        ):
            result = document.validate(evidence)
        self.assertEqual(result.validator, "document")
        self.assertNotEqual(result.status, "failed")
        self.assertEqual(result.raw["page_count"], 1)

    def test_hash_mismatch_fails(self):
        content = b"hello"
        evidence = _evidence(
            "https://example.com/notes.txt",
            "technical_documentation",
            sha256=hashlib.sha256(b"different").digest(),
        )
        with patch.object(
            document,
            "safe_get",
            return_value=FetchResponse(
                url=evidence.uri,
                status_code=200,
                content_type="text/plain",
                content=content,
                headers={},
            ),
        ):
            result = document.validate(evidence)
        self.assertEqual(result.status, "failed")

    def test_fetch_guard_failure_is_reported(self):
        evidence = _evidence("http://127.0.0.1/report.pdf", "pdf")
        with patch.object(
            document, "safe_get", side_effect=FetchError("private_address", "blocked")
        ):
            result = document.validate(evidence)
        self.assertEqual(result.status, "failed")
        self.assertEqual(result.checks[0].key, "fetch")


class DeploymentValidatorTests(SimpleTestCase):
    def test_json_api_endpoint_passes(self):
        evidence = _evidence("https://api.example.com/health", "api_endpoint")
        with patch.object(
            deployment,
            "safe_get",
            return_value=FetchResponse(
                url=evidence.uri,
                status_code=200,
                content_type="application/json",
                content=b'{"ok":true}',
                headers={},
            ),
        ):
            result = deployment.validate(evidence)
        self.assertEqual(result.status, "passed")

    def test_non_json_api_endpoint_fails(self):
        evidence = _evidence("https://api.example.com/health", "api_endpoint")
        with patch.object(
            deployment,
            "safe_get",
            return_value=FetchResponse(
                url=evidence.uri,
                status_code=200,
                content_type="text/html",
                content=b"<html></html>",
                headers={},
            ),
        ):
            result = deployment.validate(evidence)
        self.assertEqual(result.status, "failed")

    def test_server_error_fails(self):
        evidence = _evidence("https://app.example.com", "deployment_url")
        with patch.object(
            deployment,
            "safe_get",
            return_value=FetchResponse(
                url=evidence.uri,
                status_code=500,
                content_type="text/html",
                content=b"error",
                headers={},
            ),
        ):
            result = deployment.validate(evidence)
        self.assertEqual(result.status, "failed")
