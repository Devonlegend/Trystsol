from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.projects.models import ApplicationStatus, Project

from . import services
from .tasks import collect_project_task


class ProjectPulseView(APIView):
    def get_permissions(self):
        if self.request.method == "GET":
            return [AllowAny()]
        return [IsAuthenticated()]

    def get(self, request, slug):
        project = get_object_or_404(Project, slug=slug)
        if project.application_status != ApplicationStatus.APPROVED:
            return Response(status=status.HTTP_404_NOT_FOUND)
        return Response(services.pulse_payload(project))

    def post(self, request, slug):
        if not request.user.is_admin:
            return Response(
                {"error": {"code": "forbidden", "message": "Administrator role required."}},
                status=status.HTTP_403_FORBIDDEN,
            )
        project = get_object_or_404(Project, slug=slug)
        collect_project_task.delay(str(project.id))
        return Response(
            {
                "queued": True,
                "notice": "Pulse collection queued. Refresh to see new observations.",
            },
            status=status.HTTP_202_ACCEPTED,
        )
