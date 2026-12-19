from django.urls import path

from . import views

app_name = "preflight"

urlpatterns = [
    path("", views.PreflightView.as_view(), name="analyze"),
    path(
        "projects/<uuid:project_id>/wallet-labels/",
        views.WalletLabelsView.as_view(),
        name="wallet-labels",
    ),
    path(
        "proposals/<uuid:proposal_id>/decision/",
        views.ProposalDecisionView.as_view(),
        name="proposal-decision",
    ),
    path(
        "projects/<uuid:project_id>/tokenomics/",
        views.TokenomicsPlanView.as_view(),
        name="tokenomics-plan",
    ),
    path(
        "tokenomics/<uuid:plan_id>/decision/",
        views.TokenomicsDecisionView.as_view(),
        name="tokenomics-decision",
    ),
    path(
        "admin/wallet-label-proposals/",
        views.AdminWalletLabelProposalListView.as_view(),
        name="admin-wallet-label-proposals",
    ),
    path(
        "admin/tokenomics-plans/",
        views.AdminTokenomicsPlanListView.as_view(),
        name="admin-tokenomics-plans",
    ),
]
