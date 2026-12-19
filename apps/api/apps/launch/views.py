from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.common.support import public_base_url
from apps.projects.models import Project

from . import services
from .models import Launch
from .providers import LaunchProviderError
from .serializers import LaunchCreateSerializer, LaunchSubmitSerializer


def _can_view(user, launch: Launch) -> bool:
    return user.is_admin or launch.project.founder_id == user.id


def _error(exc) -> Response:
    http_status = getattr(exc, "http_status", status.HTTP_400_BAD_REQUEST)
    return Response(
        {"error": {"code": getattr(exc, "code", "launch_error"), "message": str(exc)}},
        status=http_status,
    )


class ProjectLaunchListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, project_id):
        project = get_object_or_404(Project, pk=project_id)
        if not (request.user.is_admin or project.founder_id == request.user.id):
            return Response(
                {"error": {"code": "forbidden", "message": "Not allowed."}},
                status=status.HTTP_403_FORBIDDEN,
            )
        queryset = project.launches.order_by("-created_at")
        requested_status = request.query_params.get("status")
        if requested_status:
            queryset = queryset.filter(status=requested_status)
        return Response(
            {"results": [services.launch_summary(item) for item in queryset[:100]]}
        )

    def post(self, request, project_id):
        project = get_object_or_404(Project, pk=project_id)
        if project.founder_id != request.user.id:
            return Response(
                {"error": {"code": "forbidden", "message": "Only the founder can launch."}},
                status=status.HTTP_403_FORBIDDEN,
            )
        serializer = LaunchCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            launch = services.create_launch(
                project,
                request.user,
                serializer.validated_data,
                base_url=public_base_url(request),
            )
        except services.LaunchError as exc:
            return _error(exc)
        return Response(services.launch_summary(launch), status=status.HTTP_201_CREATED)


class LaunchMetadataView(APIView):
    """Public token metadata JSON generated from the launch's simple fields."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request, launch_id):
        launch = get_object_or_404(
            Launch.objects.select_related("project"), pk=launch_id
        )
        payload = {
            "name": launch.name,
            "symbol": launch.symbol,
            "description": launch.description
            or f"{launch.name} token launched on Solana Devnet via TrystSol.",
            "properties": {
                "cluster": launch.cluster,
                "project": launch.project.slug,
            },
        }
        website = (launch.project.website or "").strip()
        if website.startswith(("http://", "https://")):
            payload["external_url"] = website
        response = JsonResponse(payload)
        response["Access-Control-Allow-Origin"] = "*"
        response["Cache-Control"] = "public, max-age=300"
        return response


class LaunchDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, launch_id):
        launch = get_object_or_404(
            Launch.objects.select_related("project"), pk=launch_id
        )
        if not _can_view(request.user, launch):
            return Response(
                {"error": {"code": "forbidden", "message": "Not allowed."}},
                status=status.HTTP_403_FORBIDDEN,
            )
        return Response(services.launch_summary(launch))


class LaunchBuildView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, launch_id):
        launch = get_object_or_404(
            Launch.objects.select_related("project"), pk=launch_id
        )
        try:
            launch = services.build_launch(launch, request.user)
        except services.LaunchError as exc:
            return _error(exc)
        except LaunchProviderError as exc:
            return _error(exc)
        return Response(services.launch_summary(launch), status=status.HTTP_201_CREATED)


class LaunchSubmitView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, launch_id):
        launch = get_object_or_404(
            Launch.objects.select_related("project"), pk=launch_id
        )
        serializer = LaunchSubmitSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            launch = services.submit_launch(
                launch,
                request.user,
                serializer.validated_data["signed_transactions"],
            )
        except services.LaunchError as exc:
            return _error(exc)
        except LaunchProviderError as exc:
            return _error(exc)
        return Response(services.launch_summary(launch))


class LaunchStatusView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, launch_id):
        launch = get_object_or_404(
            Launch.objects.select_related("project"), pk=launch_id
        )
        try:
            launch = services.refresh_launch(launch, request.user)
        except services.LaunchError as exc:
            return _error(exc)
        return Response(services.launch_summary(launch))
