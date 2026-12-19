from django.contrib import admin

from .models import Evidence, EvidenceUpload


@admin.register(EvidenceUpload)
class EvidenceUploadAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "original_filename",
        "milestone",
        "uploaded_by",
        "content_type",
        "size_bytes",
        "evidence_type",
        "created_at",
    )
    readonly_fields = (
        "id",
        "milestone",
        "uploaded_by",
        "file",
        "original_filename",
        "content_type",
        "size_bytes",
        "sha256",
        "evidence_type",
        "uri",
        "created_at",
        "updated_at",
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(Evidence)
class EvidenceAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "submission",
        "kind",
        "evidence_type",
        "upload",
        "size_bytes",
        "created_at",
    )
    list_filter = ("kind", "evidence_type")
    readonly_fields = tuple(field.name for field in Evidence._meta.fields)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
