from django.urls import path

from . import views

app_name = "project_pulse"

urlpatterns = [
    path("projects/<slug:slug>/pulse/", views.ProjectPulseView.as_view(), name="pulse"),
]
