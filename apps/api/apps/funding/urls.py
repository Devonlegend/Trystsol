from django.urls import path

from . import views

app_name = "funding"

urlpatterns = [
    path("campaigns/", views.CampaignIndexView.as_view(), name="campaign-index"),
    path(
        "projects/<uuid:project_id>/campaigns/",
        views.CampaignCreateView.as_view(),
        name="campaign-create",
    ),
    path(
        "projects/<slug:slug>/campaigns/",
        views.ProjectCampaignListView.as_view(),
        name="project-campaign-list",
    ),
    path(
        "funding/campaigns/<uuid:campaign_id>/",
        views.CampaignDetailView.as_view(),
        name="campaign-detail",
    ),
    path(
        "funding/campaigns/<uuid:campaign_id>/contribute/",
        views.ContributePrepareView.as_view(),
        name="campaign-contribute",
    ),
    path(
        "funding/campaigns/<uuid:campaign_id>/tranches/<int:tranche_index>/release/",
        views.ReleasePrepareView.as_view(),
        name="campaign-release",
    ),
    path(
        "funding/campaigns/<uuid:campaign_id>/tranches/<int:tranche_index>/approve/",
        views.ApproveReleasePrepareView.as_view(),
        name="campaign-approve-release",
    ),
    path(
        "funding/campaigns/<uuid:campaign_id>/tranches/<int:tranche_index>/vote-refund/",
        views.VoteRefundPrepareView.as_view(),
        name="campaign-vote-refund",
    ),
    path(
        "funding/campaigns/<uuid:campaign_id>/tranches/<int:tranche_index>/admin-open-refunds/",
        views.AdminOpenRefundsView.as_view(),
        name="campaign-admin-open-refunds",
    ),
    path(
        "funding/campaigns/<uuid:campaign_id>/refund/",
        views.RefundPrepareView.as_view(),
        name="campaign-refund",
    ),
]
