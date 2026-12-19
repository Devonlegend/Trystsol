from django.contrib import admin, messages

from . import services
from .models import PlanStatus, TokenomicsPlan


@admin.register(TokenomicsPlan)
class TokenomicsPlanAdmin(admin.ModelAdmin):
    list_display = (
        "mint",
        "project",
        "status",
        "source",
        "proposed_by",
        "created_at",
    )
    list_filter = ("status", "source", "project")
    search_fields = ("mint", "project__name", "project__slug")
    actions = ("approve_plans", "reject_plans")

    def get_readonly_fields(self, request, obj=None):
        return tuple(field.name for field in TokenomicsPlan._meta.fields)

    def has_add_permission(self, request):
        return False

    def has_view_permission(self, request, obj=None):
        return True

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def _decide(self, request, queryset, decision):
        decided = 0
        for plan in queryset.filter(status=PlanStatus.PENDING):
            try:
                services.decide_plan(plan=plan, admin=request.user, decision=decision)
            except services.TokenomicsError as exc:
                self.message_user(request, str(exc), level=messages.WARNING)
            else:
                decided += 1
        self.message_user(
            request,
            f"{'Approved' if decision == 'approve' else 'Rejected'} {decided} plan(s).",
            level=messages.SUCCESS,
        )

    @admin.action(description="Approve selected tokenomics plans")
    def approve_plans(self, request, queryset):
        self._decide(request, queryset, "approve")

    @admin.action(description="Reject selected tokenomics plans")
    def reject_plans(self, request, queryset):
        self._decide(request, queryset, "reject")
