"""Validated local-file evidence uploads.

Uploads are inspected by magic bytes and size before being stored. The original
filename is kept for display only; the on-disk name is a generated UUID plus a
safe extension. Nothing is executed or parsed at upload time.
"""

from __future__ import annotations

import hashlib
import os
from apps.common.models import AuditLog
from apps.milestones.models import MilestoneStatus

from .models import EvidenceType, EvidenceUpload, MAX_EVIDENCE_BYTES

UPLOAD_KINDS = {"file"}

COMPATIBLE_TYPES = {
    EvidenceType.PDF: {"application/pdf"},
    EvidenceType.TECHNICAL_DOCUMENTATION: {
        "application/pdf",
        "text/plain",
        "application/json",
    },
    EvidenceType.AUDIT_REPORT: {"application/pdf", "text/plain", "application/json"},
    EvidenceType.IMAGE: {"image/png", "image/jpeg", "image/gif", "image/webp"},
    EvidenceType.VIDEO: {"video/mp4", "video/webm", "video/quicktime"},
    EvidenceType.OTHER: {
        "application/pdf",
        "image/png",
        "image/jpeg",
        "image/gif",
        "image/webp",
        "video/mp4",
        "video/webm",
        "video/quicktime",
        "text/plain",
        "application/json",
        "application/zip",
    },
}

SUPPORTED_LABEL = "PDF, PNG/JPEG/GIF/WebP image, MP4/WebM/MOV video, text, JSON or ZIP"


class EvidenceUploadError(Exception):
    def __init__(self, message: str, code: str = "upload_invalid", http_status: int = 400):
        super().__init__(message)
        self.code = code
        self.http_status = http_status


def _sniff(head: bytes) -> str | None:
    if head.startswith(b"%PDF-"):
        return "application/pdf"
    if head.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if head.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if head.startswith((b"GIF87a", b"GIF89a")):
        return "image/gif"
    if len(head) >= 12 and head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return "image/webp"
    if len(head) >= 12 and head[4:8] == b"ftyp":
        brand = head[8:12]
        if brand == b"qt  ":
            return "video/quicktime"
        if brand in (b"isom", b"iso2", b"mp41", b"mp42", b"avc1", b"M4V ", b"dash"):
            return "video/mp4"
        return "video/mp4"
    if head.startswith(b"\x1a\x45\xdf\xa3"):
        return "video/webm"
    if head.startswith(b"PK\x03\x04"):
        return "application/zip"
    sample = head[:4096]
    if not sample:
        return None
    if b"\x00" in sample:
        return None
    try:
        text = sample.decode("utf-8")
    except UnicodeDecodeError:
        return None
    if not text.strip():
        return None
    printable = sum(1 for char in text if char.isprintable() or char in "\r\n\t")
    if printable / len(text) < 0.9:
        return None
    if text.lstrip().startswith("{") or text.lstrip().startswith("["):
        return "application/json"
    return "text/plain"


def _default_type(content_type: str) -> str:
    if content_type == "application/pdf":
        return EvidenceType.PDF
    if content_type.startswith("image/"):
        return EvidenceType.IMAGE
    if content_type.startswith("video/"):
        return EvidenceType.VIDEO
    if content_type == "application/zip":
        return EvidenceType.OTHER
    if content_type in ("text/plain", "application/json"):
        return EvidenceType.TECHNICAL_DOCUMENTATION
    return EvidenceType.OTHER


def _safe_filename(raw: str) -> str:
    name = os.path.basename((raw or "").replace("\\", "/")).strip()
    if not name:
        name = "evidence"
    # Keep display names simple and bounded.
    cleaned = "".join(ch for ch in name if ch.isprintable() and ch not in "\r\n\t")
    return cleaned[:255] or "evidence"


def _hash_stream(uploaded_file) -> tuple[str, int, str]:
    uploaded_file.seek(0)
    digest = hashlib.sha256()
    size = 0
    head = b""
    for chunk in uploaded_file.chunks():
        if not head:
            head = chunk[:4096]
        digest.update(chunk)
        size += len(chunk)
        if size > MAX_EVIDENCE_BYTES:
            raise EvidenceUploadError(
                f"The file exceeds the {MAX_EVIDENCE_BYTES // (1024 * 1024)} MiB limit.",
                "file_too_large",
            )
    uploaded_file.seek(0)
    if size == 0:
        raise EvidenceUploadError("The uploaded file is empty.", "file_empty")
    return digest.hexdigest(), size, _sniff(head) or ""


def _resolve_evidence_type(requested: str, sniffed: str) -> str:
    if requested:
        if requested not in COMPATIBLE_TYPES:
            raise EvidenceUploadError(
                "That evidence type needs a URL, not a file upload.",
                "evidence_type_not_uploadable",
            )
        if sniffed not in COMPATIBLE_TYPES[requested]:
            raise EvidenceUploadError(
                f"The file content is not compatible with '{requested}'. "
                f"Supported files: {SUPPORTED_LABEL}.",
                "content_type_mismatch",
            )
        return requested
    inferred = _default_type(sniffed)
    if sniffed not in COMPATIBLE_TYPES[inferred]:
        raise EvidenceUploadError(
            f"Unsupported file type. Supported files: {SUPPORTED_LABEL}.",
            "unsupported_file_type",
        )
    return inferred


def create_upload(
    milestone,
    user,
    uploaded_file,
    *,
    evidence_type: str = "",
    base_url: str = "",
) -> EvidenceUpload:
    from django.urls import reverse

    if milestone.project.founder_id != user.id:
        raise EvidenceUploadError(
            "Only the project founder can upload evidence for this milestone.",
            "forbidden",
            http_status=403,
        )
    if milestone.status not in (MilestoneStatus.DRAFT, MilestoneStatus.REJECTED):
        raise EvidenceUploadError(
            "This milestone is not open for a new submission.", "invalid_state"
        )
    if uploaded_file is None:
        raise EvidenceUploadError("A file is required.", "file_required")

    evidence_type = (evidence_type or "").strip()
    if evidence_type and evidence_type not in EvidenceType.values:
        raise EvidenceUploadError("Unknown evidence type.", "evidence_type_invalid")

    sha256_hex, size, sniffed = _hash_stream(uploaded_file)
    resolved_type = _resolve_evidence_type(evidence_type, sniffed)

    original_filename = _safe_filename(getattr(uploaded_file, "name", "evidence"))
    upload = EvidenceUpload(
        milestone=milestone,
        uploaded_by=user,
        original_filename=original_filename,
        content_type=sniffed,
        size_bytes=size,
        sha256=bytes.fromhex(sha256_hex),
        evidence_type=resolved_type,
    )
    relative_uri = reverse("evidence:file", kwargs={"upload_id": upload.id})
    upload.uri = f"{base_url.rstrip('/')}{relative_uri}" if base_url else relative_uri
    upload.save()
    upload.file.save(original_filename, uploaded_file, save=False)
    upload.save(update_fields=["file", "updated_at"])
    AuditLog.objects.create(
        actor=user,
        action="evidence.uploaded",
        object_type="evidence_upload",
        object_id=str(upload.id),
        metadata={
            "milestone_id": str(milestone.id),
            "filename": original_filename,
            "content_type": sniffed,
            "size_bytes": size,
            "sha256": sha256_hex,
        },
    )
    return upload


def public_base_url(request) -> str:
    from django.conf import settings

    base = (getattr(settings, "PUBLIC_API_BASE_URL", "") or "").rstrip("/")
    if base:
        return base
    return request.build_absolute_uri("/").rstrip("/")
