from django.urls import path

from . import views

app_name = "proof_engine"

urlpatterns = [
    path(
        "milestones/<uuid:milestone_id>/validation/",
        views.MilestoneValidationView.as_view(),
        name="milestone-validation",
    ),
    path(
        "milestones/<uuid:milestone_id>/criteria-evaluation/",
        views.MilestoneCriteriaEvaluationView.as_view(),
        name="milestone-criteria-evaluation",
    ),
]
