from django.contrib import admin, messages

from . import services
from .models import ProposalStatus, WalletLabel, WalletLabelProposal


@admin.register(WalletLabel)
class WalletLabelAdmin(admin.ModelAdmin):
    list_display = ("wallet", "role", "project", "declared_by", "created_at")
    list_filter = ("role", "project")
    search_fields = ("wallet", "project__name", "project__slug", "note")

    def get_readonly_fields(self, request, obj=None):
        if obj is None:
            return ("created_at", "updated_at")
        return tuple(field.name for field in obj._meta.fields)

    def has_view_permission(self, request, obj=None):
        return True

    def has_change_permission(self, request, obj=None):
        # Labels are append-only; a correction is a new row with ``supersedes``.
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(WalletLabelProposal)
class WalletLabelProposalAdmin(admin.ModelAdmin):
    list_display = (
        "wallet",
        "role",
        "project",
        "status",
        "proposed_by",
        "created_at",
    )
    list_filter = ("status", "role", "project")
    search_fields = ("wallet", "project__name", "project__slug", "note")
    actions = ("approve_proposals", "reject_proposals")

    def get_readonly_fields(self, request, obj=None):
        return tuple(field.name for field in WalletLabelProposal._meta.fields)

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
        for proposal in queryset.filter(status=ProposalStatus.PENDING):
            try:
                services.decide_proposal(
                    proposal=proposal, admin=request.user, decision=decision
                )
            except services.PreflightError as exc:
                self.message_user(request, str(exc), level=messages.WARNING)
            else:
                decided += 1
        self.message_user(
            request,
            f"{'Approved' if decision == 'approve' else 'Rejected'} {decided} proposal(s).",
            level=messages.SUCCESS,
        )

    @admin.action(description="Approve selected wallet-label proposals")
    def approve_proposals(self, request, queryset):
        self._decide(request, queryset, "approve")

    @admin.action(description="Reject selected wallet-label proposals")
    def reject_proposals(self, request, queryset):
        self._decide(request, queryset, "reject")
