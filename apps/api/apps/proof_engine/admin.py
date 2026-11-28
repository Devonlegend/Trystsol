from django.contrib import admin

from .models import EvidenceValidation


@admin.register(EvidenceValidation)
class EvidenceValidationAdmin(admin.ModelAdmin):
    list_display = ("id", "evidence", "validator", "status", "created_at")
    list_filter = ("validator", "status")
    search_fields = ("evidence__uri", "summary")
    readonly_fields = (
        "evidence",
        "validator",
        "status",
        "checks",
        "summary",
        "source",
        "source_url",
        "fetched_at",
        "dedupe_key",
        "raw",
        "created_at",
        "updated_at",
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
