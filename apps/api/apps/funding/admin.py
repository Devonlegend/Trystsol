from django.contrib import admin

from .models import Campaign, CampaignTranche, Contribution


@admin.register(Campaign)
class CampaignAdmin(admin.ModelAdmin):
    list_display = ("title", "project", "status", "goal_lamports", "total_raised", "deadline")
    list_filter = ("status", "data_origin")
    search_fields = ("title", "project__name", "campaign_pda")


@admin.register(CampaignTranche)
class CampaignTrancheAdmin(admin.ModelAdmin):
    list_display = ("campaign", "order", "milestone", "amount_lamports", "released")


@admin.register(Contribution)
class ContributionAdmin(admin.ModelAdmin):
    list_display = ("campaign", "contributor_wallet", "amount_lamports", "claimed")
    list_filter = ("claimed",)
