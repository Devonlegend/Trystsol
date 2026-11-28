from django.test import SimpleTestCase

from apps.evidence.models import EvidenceType, default_evidence_type
from apps.milestones.serializers import EvidenceInputSerializer


def _evidence(**overrides):
    data = {
        "kind": "repo",
        "uri": "https://github.com/example/orbit",
        "sha256": "a" * 64,
    }
    data.update(overrides)
    return data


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
