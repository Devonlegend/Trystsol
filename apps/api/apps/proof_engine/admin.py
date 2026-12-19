from django.contrib import admin

from .models import CriteriaEvaluation, EvidenceValidation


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


@admin.register(CriteriaEvaluation)
class CriteriaEvaluationAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "milestone",
        "submission",
        "recommendation",
        "evaluator_version",
        "created_at",
    )
    list_filter = ("recommendation", "evaluator_version")
    search_fields = ("milestone__title", "summary")
    readonly_fields = (
        "milestone",
        "submission",
        "spec_hash",
        "schema_version",
        "evaluator_version",
        "recommendation",
        "deliverables",
        "summary",
        "dedupe_key",
        "created_at",
        "updated_at",
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
