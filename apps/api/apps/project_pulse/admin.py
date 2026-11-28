from django.contrib import admin

from .models import ProjectMetric


@admin.register(ProjectMetric)
class ProjectMetricAdmin(admin.ModelAdmin):
    list_display = ("project", "metric_type", "status", "observed_at")
    list_filter = ("metric_type", "status")
    search_fields = ("project__name", "project__slug")
    readonly_fields = (
        "project",
        "metric_type",
        "status",
        "value",
        "source",
        "source_url",
        "observed_at",
        "data_origin",
        "caveats",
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
