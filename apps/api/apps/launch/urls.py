from django.urls import path

from . import views

app_name = "launch"

urlpatterns = [
    path(
        "projects/<uuid:project_id>/launches/",
        views.ProjectLaunchListCreateView.as_view(),
        name="project-launch-list-create",
    ),
    path("launches/<uuid:launch_id>/", views.LaunchDetailView.as_view(), name="detail"),
    path(
        "launches/<uuid:launch_id>/metadata.json",
        views.LaunchMetadataView.as_view(),
        name="metadata",
    ),
    path("launches/<uuid:launch_id>/build/", views.LaunchBuildView.as_view(), name="build"),
    path("launches/<uuid:launch_id>/submit/", views.LaunchSubmitView.as_view(), name="submit"),
    path("launches/<uuid:launch_id>/status/", views.LaunchStatusView.as_view(), name="status"),
]
