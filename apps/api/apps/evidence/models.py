from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from apps.common.models import DataOrigin, UUIDTimeStampedModel

MAX_EVIDENCE_BYTES = 25 * 1024 * 1024
SAFE_UPLOAD_EXTENSIONS = {
    ".pdf",
    ".png",
    ".jpg",
    ".jpeg",
    ".gif",
    ".webp",
    ".mp4",
    ".webm",
    ".mov",
    ".txt",
    ".md",
    ".json",
    ".zip",
}


class EvidenceKind(models.TextChoices):
    REPO = "repo", "Repository"
    DOCUMENT = "document", "Document"
    URL = "url", "URL"
    FILE = "file", "File"


class EvidenceType(models.TextChoices):
    """What the evidence claims to be. Storage shape is tracked separately by kind."""

    GITHUB_REPOSITORY = "github_repository", "GitHub repository"
    GITHUB_COMMIT = "github_commit", "GitHub commit"
    PULL_REQUEST = "pull_request", "Pull request"
    GITHUB_RELEASE = "github_release", "GitHub release"
    GITHUB_ACTIONS = "github_actions", "GitHub Actions run"
    SOLANA_TRANSACTION = "solana_transaction", "Solana transaction"
    SOLANA_PROGRAM_ID = "solana_program_id", "Solana program ID"
    DEPLOYMENT_URL = "deployment_url", "Deployment URL"
    API_ENDPOINT = "api_endpoint", "API endpoint"
    TECHNICAL_DOCUMENTATION = "technical_documentation", "Technical documentation"
    PDF = "pdf", "PDF"
    IMAGE = "image", "Image"
    VIDEO = "video", "Video"
    AUDIT_REPORT = "audit_report", "Audit report"
    OTHER = "other", "Other"


DEFAULT_EVIDENCE_TYPE_BY_KIND = {
    EvidenceKind.REPO: EvidenceType.GITHUB_REPOSITORY,
    EvidenceKind.DOCUMENT: EvidenceType.TECHNICAL_DOCUMENTATION,
    EvidenceKind.URL: EvidenceType.OTHER,
    EvidenceKind.FILE: EvidenceType.OTHER,
}


def default_evidence_type(kind: str) -> str:
    """Backwards-compatible default for submissions that omit a type."""
    return DEFAULT_EVIDENCE_TYPE_BY_KIND.get(kind, EvidenceType.OTHER)


def evidence_upload_path(instance, filename: str) -> str:
    """Store uploads under a random id; never trust the user's filename on disk."""
    suffix = Path(filename).suffix.lower()
    if suffix not in SAFE_UPLOAD_EXTENSIONS:
        suffix = ""
    return f"evidence/{instance.id}{suffix}"


class EvidenceUpload(UUIDTimeStampedModel):
    """An uploaded evidence file staged by a founder before submission.

    The bytes are stored locally and served through a controlled download view.
    A file only becomes public after it is attached to a confirmed submission.
    """

    milestone = models.ForeignKey(
        "milestones.Milestone", on_delete=models.CASCADE, related_name="evidence_uploads"
    )
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="evidence_uploads",
    )
    file = models.FileField(upload_to=evidence_upload_path, max_length=255)
    original_filename = models.CharField(max_length=255)
    content_type = models.CharField(max_length=128)
    size_bytes = models.PositiveBigIntegerField()
    sha256 = models.BinaryField(max_length=32)
    evidence_type = models.CharField(
        max_length=32, choices=EvidenceType.choices, default=EvidenceType.OTHER
    )
    uri = models.CharField(max_length=2048, blank=True)

    class Meta:
        db_table = "evidence_upload"
        indexes = [
            models.Index(fields=["milestone", "created_at"]),
            models.Index(fields=["milestone", "uploaded_by"]),
        ]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(evidence_type__in=[c[0] for c in EvidenceType.choices]),
                name="evidence_upload_type_valid",
            ),
        ]

    def clean(self):
        if self.size_bytes and self.size_bytes > MAX_EVIDENCE_BYTES:
            raise ValidationError({"size_bytes": "Evidence exceeds the 25 MiB limit."})

    def __str__(self) -> str:
        return f"{self.milestone_id}:{self.original_filename}"


class Evidence(UUIDTimeStampedModel):
    submission = models.ForeignKey(
        "milestones.MilestoneSubmission", on_delete=models.CASCADE, related_name="evidence"
    )
    upload = models.ForeignKey(
        EvidenceUpload,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="evidence_items",
    )
    kind = models.CharField(max_length=16, choices=EvidenceKind.choices)
    evidence_type = models.CharField(
        max_length=32, choices=EvidenceType.choices, default=EvidenceType.OTHER
    )
    uri = models.CharField(max_length=2048)
    sha256 = models.BinaryField(max_length=32)
    content_type = models.CharField(max_length=128, blank=True)
    size_bytes = models.PositiveBigIntegerField(default=0)
    data_origin = models.CharField(
        max_length=16, choices=DataOrigin.choices, default=DataOrigin.DEVNET
    )

    class Meta:
        db_table = "evidence_evidence"
        indexes = [
            models.Index(fields=["submission"]),
            models.Index(fields=["evidence_type"]),
        ]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(kind__in=[c[0] for c in EvidenceKind.choices]),
                name="evidence_kind_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(evidence_type__in=[c[0] for c in EvidenceType.choices]),
                name="evidence_type_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(data_origin__in=[c[0] for c in DataOrigin.choices]),
                name="evidence_data_origin_valid",
            ),
        ]

    def clean(self):
        if self.size_bytes and self.size_bytes > MAX_EVIDENCE_BYTES:
            raise ValidationError({"size_bytes": "Evidence exceeds the 25 MiB limit."})

    def __str__(self) -> str:
        return f"{self.kind}:{self.uri}"
