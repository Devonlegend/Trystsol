from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView

from apps.common.request_ip import client_ip
from apps.projects.models import ApplicationStatus, Project
from apps.tokenomics import serializers as tokenomics_serializers
from apps.tokenomics import services as tokenomics_services
from apps.tokenomics.models import PlanStatus, TokenomicsPlan

from . import services
from .models import ProposalStatus, WalletLabelProposal
from .serializers import (
    PreflightRequestSerializer,
    ProposalDecisionRequest,
    WalletLabelProposalRequest,
)


class PreflightThrottle(AnonRateThrottle):
    scope = "preflight"

    def get_ident(self, request):
        return client_ip(request)


class PreflightView(APIView):
    """Public, read-only Devnet or Mainnet pre-flight report.

    Accepts a mint, a wallet, an unsigned transaction, or a combination. Nothing is
    signed, submitted or persisted.
    """

    permission_classes = [AllowAny]
    throttle_classes = [PreflightThrottle]

    def _run(self, data):
        project = None
        slug = data.get("project")
        if slug:
            project = Project.objects.filter(
                slug=slug, application_status=ApplicationStatus.APPROVED
            ).first()
            if project is None:
                return Response(
                    {"error": {"code": "not_found", "message": "Project not found."}},
                    status=status.HTTP_404_NOT_FOUND,
                )
        try:
            report = services.build_report(
                chain=data.get("chain", "devnet"),
                mint=data.get("mint"),
                wallet=data.get("wallet"),
                address=data.get("address"),
                transaction=data.get("transaction"),
                project=project,
            )
        except services.PreflightError as exc:
            return Response(
                {"error": {"code": "preflight_error", "message": str(exc)}},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(report)

    def post(self, request):
        serializer = PreflightRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return self._run(serializer.validated_data)

    def get(self, request):
        serializer = PreflightRequestSerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)
        return self._run(serializer.validated_data)


class WalletLabelsView(APIView):
    """Published labels plus proposals for one project (founder or admin)."""

    permission_classes = [IsAuthenticated]

    def _project(self, request, project_id):
        project = get_object_or_404(Project, pk=project_id)
        if not (request.user.is_admin or project.founder_id == request.user.id):
            return None
        return project

    def get(self, request, project_id):
        project = self._project(request, project_id)
        if project is None:
            return Response(status=status.HTTP_404_NOT_FOUND)
        labels = services.active_labels(project)
        proposals = project.wallet_label_proposals.select_related(
            "proposed_by", "decided_by"
        )[:50]
        return Response(
            {
                "labels": [services.label_payload(label) for label in labels],
                "proposals": [services.proposal_payload(item) for item in proposals],
                "notice": (
                    "Labels are declarations. TrystSol does not verify ownership or "
                    "control. A founder proposal becomes public only after admin approval."
                ),
            }
        )

    def post(self, request, project_id):
        project = self._project(request, project_id)
        if project is None:
            return Response(status=status.HTTP_404_NOT_FOUND)
        serializer = WalletLabelProposalRequest(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            proposal = services.propose_label(
                project=project,
                user=request.user,
                wallet=serializer.validated_data["wallet"],
                role=serializer.validated_data["role"],
                evidence_url=serializer.validated_data.get("evidence_url", ""),
                note=serializer.validated_data.get("note", ""),
            )
        except services.PreflightError as exc:
            return Response(
                {"error": {"code": "invalid_proposal", "message": str(exc)}},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(
            {"proposal": services.proposal_payload(proposal)},
            status=status.HTTP_201_CREATED,
        )


class ProposalDecisionView(APIView):
    """Admin approval or rejection of a wallet-label proposal."""

    permission_classes = [IsAuthenticated]

    def post(self, request, proposal_id):
        if not request.user.is_admin:
            return Response(
                {"error": {"code": "forbidden", "message": "Administrator role required."}},
                status=status.HTTP_403_FORBIDDEN,
            )
        proposal = get_object_or_404(
            WalletLabelProposal.objects.select_related("project"), pk=proposal_id
        )
        serializer = ProposalDecisionRequest(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            label = services.decide_proposal(
                proposal=proposal,
                admin=request.user,
                decision=serializer.validated_data["decision"],
                note=serializer.validated_data.get("note", ""),
            )
        except services.PreflightError as exc:
            return Response(
                {"error": {"code": "invalid_decision", "message": str(exc)}},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(
            {
                "proposal": services.proposal_payload(proposal),
                "label": services.label_payload(label) if label else None,
            }
        )


class AdminWalletLabelProposalListView(APIView):
    """Admin moderation queue for wallet-label proposals across projects."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        if not request.user.is_admin:
            return Response(
                {"error": {"code": "forbidden", "message": "Administrator role required."}},
                status=status.HTTP_403_FORBIDDEN,
            )
        queryset = WalletLabelProposal.objects.select_related(
            "project", "proposed_by", "decided_by"
        ).order_by("-created_at")
        requested_status = request.query_params.get("status", "pending")
        if requested_status != "all":
            if requested_status not in ProposalStatus.values:
                return Response(
                    {"error": {"code": "validation_error", "message": "Unknown status."}},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            queryset = queryset.filter(status=requested_status)
        return Response(
            {
                "results": [
                    {
                        **services.proposal_payload(proposal),
                        "project": {
                            "id": str(proposal.project_id),
                            "name": proposal.project.name,
                            "slug": proposal.project.slug,
                        },
                    }
                    for proposal in queryset[:200]
                ]
            }
        )


class AdminTokenomicsPlanListView(APIView):
    """Admin moderation queue for declared tokenomics plans across projects."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        if not request.user.is_admin:
            return Response(
                {"error": {"code": "forbidden", "message": "Administrator role required."}},
                status=status.HTTP_403_FORBIDDEN,
            )
        queryset = TokenomicsPlan.objects.select_related(
            "project", "proposed_by", "decided_by"
        ).order_by("-created_at")
        requested_status = request.query_params.get("status", "pending")
        if requested_status != "all":
            if requested_status not in PlanStatus.values:
                return Response(
                    {"error": {"code": "validation_error", "message": "Unknown status."}},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            queryset = queryset.filter(status=requested_status)
        return Response(
            {
                "results": [
                    {
                        **tokenomics_services.plan_payload(plan),
                        "project": {
                            "id": str(plan.project_id),
                            "name": plan.project.name,
                            "slug": plan.project.slug,
                        },
                    }
                    for plan in queryset[:200]
                ]
            }
        )


class TokenomicsPlanView(APIView):
    """Approved tokenomics plan plus pending proposals for one project."""

    permission_classes = [IsAuthenticated]

    def _project(self, request, project_id):
        project = get_object_or_404(Project, pk=project_id)
        if not (request.user.is_admin or project.founder_id == request.user.id):
            return None
        return project

    def get(self, request, project_id):
        project = self._project(request, project_id)
        if project is None:
            return Response(status=status.HTTP_404_NOT_FOUND)
        plan = tokenomics_services.active_plan(project)
        pending = project.tokenomics_plans.filter(status=PlanStatus.PENDING)[:10]
        return Response(
            {
                "plan": tokenomics_services.plan_payload(plan) if plan else None,
                "pending": [
                    tokenomics_services.plan_payload(item) for item in pending
                ],
                "notice": (
                    "Allocations are declared by the project and become public only "
                    "after admin approval. Verification compares declared amounts "
                    "with observed token-account balances; it does not prove ownership."
                ),
            }
        )

    def post(self, request, project_id):
        project = self._project(request, project_id)
        if project is None:
            return Response(status=status.HTTP_404_NOT_FOUND)
        serializer = tokenomics_serializers.TokenomicsPlanRequest(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            plan = tokenomics_services.propose_plan(
                project=project,
                user=request.user,
                mint=serializer.validated_data["mint"],
                total_supply=serializer.validated_data["total_supply"],
                buckets=serializer.validated_data["buckets"],
                source=serializer.validated_data["source"],
                evidence_url=serializer.validated_data.get("evidence_url", ""),
                notes=serializer.validated_data.get("notes", ""),
            )
        except tokenomics_services.TokenomicsError as exc:
            return Response(
                {"error": {"code": "invalid_plan", "message": str(exc)}},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(
            {"plan": tokenomics_services.plan_payload(plan)},
            status=status.HTTP_201_CREATED,
        )


class TokenomicsDecisionView(APIView):
    """Admin approval or rejection of a tokenomics plan."""

    permission_classes = [IsAuthenticated]

    def post(self, request, plan_id):
        if not request.user.is_admin:
            return Response(
                {"error": {"code": "forbidden", "message": "Administrator role required."}},
                status=status.HTTP_403_FORBIDDEN,
            )
        plan = get_object_or_404(
            TokenomicsPlan.objects.select_related("project"), pk=plan_id
        )
        serializer = tokenomics_serializers.PlanDecisionRequest(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            plan = tokenomics_services.decide_plan(
                plan=plan,
                admin=request.user,
                decision=serializer.validated_data["decision"],
                note=serializer.validated_data.get("note", ""),
            )
        except tokenomics_services.TokenomicsError as exc:
            return Response(
                {"error": {"code": "invalid_decision", "message": str(exc)}},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response({"plan": tokenomics_services.plan_payload(plan)})
