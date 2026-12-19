from django.http import FileResponse
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.common.support import public_base_url
from apps.milestones.models import Milestone

from .models import EvidenceUpload
from .uploads import EvidenceUploadError, create_upload

INLINE_CONTENT_TYPES = {
    "application/pdf",
    "image/png",
    "image/jpeg",
    "image/gif",
    "image/webp",
    "video/mp4",
    "video/webm",
    "video/quicktime",
}


def upload_payload(upload: EvidenceUpload) -> dict:
    return {
        "id": upload.id,
        "milestone_id": upload.milestone_id,
        "uri": upload.uri,
        "sha256": bytes(upload.sha256).hex() if upload.sha256 else "",
        "content_type": upload.content_type,
        "size_bytes": upload.size_bytes,
        "original_filename": upload.original_filename,
        "evidence_type": upload.evidence_type,
        "kind": "file",
        "created_at": upload.created_at,
    }


class EvidenceUploadView(APIView):
    """Upload a file as staged evidence for a founder's own draft milestone."""

    permission_classes = [IsAuthenticated]

    def post(self, request, milestone_id):
        milestone = get_object_or_404(
            Milestone.objects.select_related("project"), pk=milestone_id
        )
        uploaded = request.FILES.get("file")
        try:
            upload = create_upload(
                milestone,
                request.user,
                uploaded,
                evidence_type=request.data.get("evidence_type", ""),
                base_url=public_base_url(request),
            )
        except EvidenceUploadError as exc:
            return Response(
                {"error": {"code": exc.code, "message": str(exc)}},
                status=exc.http_status,
            )
        return Response({"upload": upload_payload(upload)}, status=status.HTTP_201_CREATED)


class EvidenceFileView(APIView):
    """Serve a stored evidence file.

    Staged uploads are visible only to their uploader or an admin. Once a file
    is attached to a confirmed submission it is publicly readable, matching the
    public evidence reference written on-chain.
    """

    permission_classes = [AllowAny]

    def _can_access(self, request, upload: EvidenceUpload) -> bool:
        if upload.evidence_items.exists():
            return True
        user = getattr(request, "user", None)
        if user is None or not getattr(user, "is_authenticated", False):
            return False
        return bool(getattr(user, "is_admin", False) or upload.uploaded_by_id == user.id)

    def get(self, request, upload_id):
        upload = get_object_or_404(EvidenceUpload, pk=upload_id)
        if not self._can_access(request, upload):
            return Response(
                {"error": {"code": "forbidden", "message": "Not allowed."}},
                status=status.HTTP_403_FORBIDDEN,
            )
        try:
            handle = upload.file.open("rb")
        except (FileNotFoundError, OSError):
            return Response(
                {"error": {"code": "file_missing", "message": "The stored file is missing."}},
                status=status.HTTP_404_NOT_FOUND,
            )
        content_type = upload.content_type or "application/octet-stream"
        response = FileResponse(
            handle,
            content_type=content_type,
            filename=upload.original_filename or "evidence",
            as_attachment=content_type not in INLINE_CONTENT_TYPES,
        )
        response["X-Content-Type-Options"] = "nosniff"
        response["Content-Security-Policy"] = "default-src 'none'; sandbox"
        response["Cache-Control"] = "private, max-age=300"
        return response
