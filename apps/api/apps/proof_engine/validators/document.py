"""Deterministic document and media checks.

Fetches externally hosted evidence through the SSRF guard, or reads a stored
upload, verifies the content hash, and for PDFs extracts basic metadata and
text. It does not judge whether the document's content satisfies a milestone.
"""

from __future__ import annotations

import hashlib
import io

from django.utils import timezone

from ..http import FetchError, safe_get
from ..models import ValidatorKind
from .base import ValidationResult, failed, passed, skipped

MAX_DOCUMENT_BYTES = 10 * 1024 * 1024
PDF_TYPES = {"pdf", "technical_documentation", "audit_report"}
MEDIA_TYPES = {"image", "video"}


def _hash_check(evidence, content: bytes):
    expected = bytes(evidence.sha256).hex() if evidence.sha256 else ""
    observed = hashlib.sha256(content).hexdigest()
    if expected and expected == observed:
        return passed("sha256", "Content hash matches the submission", observed)
    if expected:
        return failed(
            "sha256",
            "Content hash matches the submission",
            f"Expected {expected[:16]}…, observed {observed[:16]}….",
        )
    return skipped("sha256", "Content hash matches the submission", "No hash recorded.")


def _result(
    evidence,
    checks,
    summary,
    *,
    source="Direct HTTP fetch",
    source_url,
    fetched_at,
    raw=None,
):
    return ValidationResult(
        validator=ValidatorKind.DOCUMENT,
        checks=checks,
        summary=summary,
        source=source,
        source_url=source_url,
        fetched_at=fetched_at,
        raw=raw or {},
    )


def _read_stored_upload(evidence):
    upload = evidence.upload
    try:
        with upload.file.open("rb") as handle:
            content = handle.read(MAX_DOCUMENT_BYTES + 1)
    except Exception as exc:  # missing file, storage error
        return None, None, f"{type(exc).__name__}: {str(exc)[:200]}"
    if len(content) > MAX_DOCUMENT_BYTES:
        return None, None, f"File exceeds {MAX_DOCUMENT_BYTES} bytes."
    content_type = upload.content_type or "application/octet-stream"
    return content, content_type, None


def validate(evidence) -> ValidationResult:
    fetched_at = timezone.now()
    upload = None
    if getattr(evidence, "upload_id", None):
        upload = evidence.upload

    if upload is not None:
        content, content_type, error = _read_stored_upload(evidence)
        if error:
            return _result(
                evidence,
                [failed("fetch", "Evidence file is readable", error)],
                "The stored evidence file could not be read.",
                source="TrystSol stored evidence",
                source_url=evidence.uri,
                fetched_at=fetched_at,
            )
        checks = [
            passed("stored_file", "Evidence file is stored", f"{len(content)} bytes"),
            passed("content_type", "File content type", content_type),
            passed("size", "File size", f"{len(content)} bytes"),
            _hash_check(evidence, content),
        ]
        raw = {
            "content_type": content_type,
            "body_sha256": hashlib.sha256(content).hexdigest(),
            "size_bytes": len(content),
            "upload_id": str(upload.id),
            "original_filename": upload.original_filename,
        }
        source = "TrystSol stored evidence"
        source_url = evidence.uri or upload.uri
    else:
        try:
            response = safe_get(evidence.uri, max_bytes=MAX_DOCUMENT_BYTES)
        except FetchError as exc:
            return _result(
                evidence,
                [failed("fetch", "Evidence is reachable", f"{exc.code}: {exc}")],
                "The evidence could not be fetched safely.",
                source_url=evidence.uri,
                fetched_at=fetched_at,
            )

        checks = [
            (
                passed("status", "HTTP status", str(response.status_code))
                if 200 <= response.status_code < 300
                else failed("status", "HTTP status", str(response.status_code))
            ),
            passed("content_type", "Response content type", response.content_type or "unknown"),
            passed("size", "Response size", f"{len(response.content)} bytes"),
            _hash_check(evidence, response.content),
        ]
        raw = {
            "status_code": response.status_code,
            "content_type": response.content_type,
            "body_sha256": response.body_sha256,
            "size_bytes": len(response.content),
        }
        source = "Direct HTTP fetch"
        source_url = response.url
        content = response.content
        content_type = response.content_type or ""

    evidence_type = evidence.evidence_type
    is_pdf = content[:5] == b"%PDF-"

    if evidence_type == "pdf" or (evidence_type in PDF_TYPES and is_pdf):
        if not is_pdf:
            checks.append(failed("pdf_signature", "File is a PDF", "Missing %PDF- header."))
            return _result(
                evidence,
                checks,
                "The file is not a valid PDF.",
                source=source,
                source_url=source_url,
                fetched_at=fetched_at,
                raw=raw,
            )
        checks.append(passed("pdf_signature", "File is a PDF"))
        try:
            from pypdf import PdfReader

            reader = PdfReader(io.BytesIO(content))
            page_count = len(reader.pages)
            text_parts = []
            for page in reader.pages[:10]:
                text_parts.append(page.extract_text() or "")
            text = "\n".join(text_parts).strip()
            metadata = {
                str(key): str(value)[:200]
                for key, value in (reader.metadata or {}).items()
            }
            checks.append(passed("pages", "PDF page count", str(page_count)))
            checks.append(
                passed("pdf_metadata", "PDF metadata", str(len(metadata)) + " fields")
            )
            if text:
                checks.append(
                    passed("text_extracted", "Text extracted", f"{len(text)} characters")
                )
            else:
                checks.append(
                    skipped(
                        "text_extracted",
                        "Text extracted",
                        "No extractable text; the document may be scanned.",
                    )
                )
            raw.update(
                {
                    "page_count": page_count,
                    "metadata": metadata,
                    "text_preview": text[:500],
                }
            )
            summary = (
                "The PDF is stored and reachable, its hash was checked, and text "
                "extraction was attempted. Content quality is not judged."
            )
        except Exception as exc:  # pypdf raises several parser-specific errors
            checks.append(
                failed("pdf_parse", "PDF can be parsed", str(exc)[:200])
            )
            summary = "The PDF could not be parsed."
    elif evidence_type in MEDIA_TYPES:
        prefix = "image/" if evidence_type == "image" else "video/"
        if content_type.startswith(prefix):
            checks.append(passed("media_type", "Media type matches", content_type))
        else:
            checks.append(
                failed(
                    "media_type",
                    "Media type matches",
                    f"Expected {prefix}*, got {content_type or 'unknown'}.",
                )
            )
        summary = "The media file is stored and reachable and its type/hash are recorded."
    else:
        try:
            text = content.decode("utf-8", errors="replace")
            preview = text[:500]
            checks.append(
                passed("text_readable", "Document text is readable", f"{len(text)} chars")
            )
            raw["text_preview"] = preview
        except Exception:
            checks.append(
                skipped("text_readable", "Document text is readable", "Binary content.")
            )
        summary = (
            "The document is stored and reachable and its hash was checked. Content "
            "quality is not judged."
        )

    return _result(
        evidence,
        checks,
        summary,
        source=source,
        source_url=source_url,
        fetched_at=fetched_at,
        raw=raw,
    )
