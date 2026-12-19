from django.urls import path

from . import views

app_name = "evidence"

urlpatterns = [
    path("u/<uuid:upload_id>/", views.EvidenceFileView.as_view(), name="file"),
    path(
        "milestones/<uuid:milestone_id>/upload/",
        views.EvidenceUploadView.as_view(),
        name="upload",
    ),
]
