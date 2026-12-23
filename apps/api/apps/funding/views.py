from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.chain.services import serialize_intent
from apps.projects.models import Project

from . import services
from .models import Campaign
from .serializers import CampaignCreateSerializer, ContributeSerializer


def _error(exc: services.FundingError) -> Response:
    return Response(
        {"error": {"code": exc.code, "message": str(exc)}},
        status=exc.http_status,
    )


class ProjectCampaignListView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, slug):
        project = get_object_or_404(Project, slug=slug)
        queryset = (
            Campaign.objects.filter(project=project, status__in=[
                "active", "refunding", "completed"
            ])
            .select_related("project")
            .order_by("-created_at")
        )
        user = request.user if request.user.is_authenticated else None
        return Response(
            {"results": [services.campaign_summary(item, user) for item in queryset[:20]]}
        )


class CampaignIndexView(APIView):
    """Public browse list of all Devnet sandbox campaigns."""

    permission_classes = [AllowAny]

    def get(self, request):
        queryset = (
            Campaign.objects.filter(
                status__in=["active", "refunding", "completed"],
                project__application_status="approved",
            )
            .select_related("project", "launch")
            .order_by("-created_at")
        )
        user = request.user if request.user.is_authenticated else None
        return Response(
            {"results": [services.campaign_summary(item, user) for item in queryset[:50]]}
        )


class CampaignCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, project_id):
        project = get_object_or_404(Project, pk=project_id)
        if project.founder_id != request.user.id:
            return Response(
                {"error": {"code": "forbidden", "message": "Only the founder can create a campaign."}},
                status=status.HTTP_403_FORBIDDEN,
            )
        serializer = CampaignCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            campaign, intent = services.create_campaign(
                project, request.user, serializer.validated_data
            )
        except services.FundingError as exc:
            return _error(exc)
        return Response(
            {
                "campaign": services.campaign_summary(campaign, request.user),
                "intent": serialize_intent(intent),
            },
            status=status.HTTP_201_CREATED,
        )


class CampaignDetailView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, campaign_id):
        campaign = get_object_or_404(
            Campaign.objects.select_related("project"), pk=campaign_id
        )
        user = request.user if request.user.is_authenticated else None
        return Response(services.campaign_summary(campaign, user))


class ContributePrepareView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, campaign_id):
        campaign = get_object_or_404(Campaign, pk=campaign_id)
        serializer = ContributeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            intent = services.prepare_contribution(
                campaign,
                request.user,
                amount_lamports=serializer.validated_data["amount_lamports"],
            )
        except services.FundingError as exc:
            return _error(exc)
        return Response({"intent": serialize_intent(intent)}, status=status.HTTP_201_CREATED)


class ReleasePrepareView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, campaign_id, tranche_index):
        campaign = get_object_or_404(Campaign, pk=campaign_id)
        try:
            intent = services.prepare_release(campaign, tranche_index, request.user)
        except services.FundingError as exc:
            return _error(exc)
        return Response({"intent": serialize_intent(intent)}, status=status.HTTP_201_CREATED)


class ApproveReleasePrepareView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, campaign_id, tranche_index):
        campaign = get_object_or_404(Campaign, pk=campaign_id)
        try:
            intent = services.prepare_approve_release(campaign, tranche_index, request.user)
        except services.FundingError as exc:
            return _error(exc)
        return Response({"intent": serialize_intent(intent)}, status=status.HTTP_201_CREATED)


class VoteRefundPrepareView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, campaign_id, tranche_index):
        campaign = get_object_or_404(Campaign, pk=campaign_id)
        try:
            intent = services.prepare_vote_refund(campaign, tranche_index, request.user)
        except services.FundingError as exc:
            return _error(exc)
        return Response({"intent": serialize_intent(intent)}, status=status.HTTP_201_CREATED)


class AdminOpenRefundsView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, campaign_id, tranche_index):
        campaign = get_object_or_404(Campaign, pk=campaign_id)
        try:
            intent = services.prepare_admin_open_refunds(campaign, tranche_index, request.user)
        except services.FundingError as exc:
            return _error(exc)
        return Response({"intent": serialize_intent(intent)}, status=status.HTTP_201_CREATED)


class RefundPrepareView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, campaign_id):
        campaign = get_object_or_404(Campaign, pk=campaign_id)
        try:
            intent = services.prepare_refund(campaign, request.user)
        except services.FundingError as exc:
            return _error(exc)
        return Response({"intent": serialize_intent(intent)}, status=status.HTTP_201_CREATED)
