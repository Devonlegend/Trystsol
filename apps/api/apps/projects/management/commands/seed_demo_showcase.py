"""Curate realistic demo data for a local workshop pitch.

This command is idempotent. It turns the E2E-generated Orbit Tools project into a
polished showcase record (real-looking copy, hosted criteria spec, uploaded PDF
evidence, reviewer comments), repurposes three approved-onchain E2E projects into
distinct demo projects, archives unused E2E artifacts from Explore, and seeds one
submitted project for the admin application queue.

It does not change on-chain commitments. It is for the Devnet staging demo only.
"""

from __future__ import annotations

import hashlib
import uuid

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.utils import timezone
from solders.keypair import Keypair

from apps.accounts.models import User, UserRole, Wallet
from apps.evidence import models as evidence_models
from apps.evidence import uploads as evidence_uploads
from apps.milestones.models import Milestone, MilestoneSubmission, VerificationCriteria
from apps.preflight import services as label_services
from apps.projects.models import (
    ApplicationStatus,
    FounderProfile,
    Project,
    ProjectCategory,
)
from apps.proof_engine import services as proof_services
from apps.proof_engine.criteria import normalise_spec, spec_hash, validate_spec
from apps.reviews.models import Review
from apps.tokenomics.models import PlanStatus, TokenomicsPlan

REPO_URL = "https://github.com/Devonlegend/Trystsol"
CRITERIA_URL = "https://github.com/Devonlegend/Trystsol/blob/main/docs/PROOF_OF_BUILD.md"
MAIN_SLUG = "orbit-tools-devnet-e2e-10"
UPLOAD_FILENAME = "orbit-indexer-v1-evidence.pdf"


def _pdf_bytes() -> bytes:
    lines = [
        (18, "Orbit Tools - Milestone 1 Evidence"),
        (12, "Indexer v1: durable cursor + backfill + public status page"),
        (10, "Project: Orbit Tools"),
        (10, "Network: Solana Devnet"),
        (10, ""),
        (11, "What was delivered"),
        (9, "- Node 22 indexer reads Program accounts on Devnet and writes idempotent snapshots to the API."),
        (9, "- Signature polling uses a durable processed-signature cursor; backfill replays after outages."),
        (9, "- Public status page shows the current cursor signature and last ingest time."),
        (9, "- Account-state re-reads and explicit Borsh decoding avoid trusting snapshots alone."),
        (10, ""),
        (11, "Verification links"),
        (9, "- Program ID: CThoKseeGQf6wN4jVADhLm549Nw89rsNL8p684iTK8BB"),
        (9, "- Repository: https://github.com/Devonlegend/Trystsol"),
        (9, "- Project PDA: 42KgSLwG (Solana Devnet registry account)"),
        (10, ""),
        (11, "Reviewer focus"),
        (9, "- Confirm the cursor survives a restart and does not double-ingest a signature."),
        (9, "- Confirm the backfill path rebuilds project and milestone state after a blanked API."),
        (9, "- Confirm the evidence hash matches this file and the submission record."),
        (10, ""),
        (11, "Prepared by"),
        (9, "Orbit Tools team - Devnet staging demo evidence bundle - 2026-12-19"),
        (10, ""),
        (9, "This is a Devnet demonstration artifact. It is not an audited security report."),
    ]
    content = []
    y = 750
    for size, text in lines:
        escaped = text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        content.append(f"BT /F1 {size} Tf 48 {y} Td ({escaped}) Tj ET")
        y -= size + (6 if text else 2)
    stream = "\n".join(content).encode("latin-1", errors="replace")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out = b"%PDF-1.4\n"
    offsets = [0]
    for index, obj in enumerate(objects, start=1):
        offsets.append(len(out))
        out += f"{index} 0 obj\n".encode() + obj + b"\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objects) + 1}\n".encode()
    out += b"0000000000 65535 f \n"
    for offset in offsets[1:]:
        out += f"{offset:010d} 00000 n \n".encode()
    out += (
        b"trailer\n<< /Size "
        + str(len(objects) + 1).encode()
        + b" /Root 1 0 R >>\nstartxref\n"
        + str(xref).encode()
        + b"\n%%EOF\n"
    )
    return out


def _category(slug: str, name: str) -> ProjectCategory:
    category, _ = ProjectCategory.objects.get_or_create(slug=slug, defaults={"name": name})
    if category.name != name:
        category.name = name
        category.save(update_fields=["name", "updated_at"])
    return category


def _founder(display_name: str, bio: str) -> User:
    user = User.objects.filter(display_name=display_name, role=UserRole.FOUNDER).first()
    if user is None:
        user = User.objects.create_user(role=UserRole.FOUNDER, display_name=display_name)
    if not user.wallets.filter(is_primary=True).exists():
        Wallet.objects.create(
            user=user,
            address=str(Keypair().pubkey()),
            is_primary=True,
        )
    profile, _ = FounderProfile.objects.get_or_create(
        user=user, defaults={"display_name": display_name}
    )
    profile.display_name = display_name
    profile.bio = bio
    profile.save(update_fields=["display_name", "bio", "updated_at"])
    return user


class Command(BaseCommand):
    help = "Curate realistic showcase data for local workshop demos."

    def handle(self, *args, **options):
        dev_tooling = _category("developer-tooling", "Developer Tooling")
        payments = _category("payments", "Payments")
        treasury_cat = _category("dao-treasury", "DAO & Treasury")
        security = _category("wallet-security", "Wallet Security")

        orbit = Project.objects.get(slug=MAIN_SLUG)
        orbit_founder = orbit.founder
        orbit_founder.display_name = "Orbit Tools"
        orbit_founder.save(update_fields=["display_name", "updated_at"])
        orbit_profile, _ = FounderProfile.objects.get_or_create(
            user=orbit_founder, defaults={"display_name": "Orbit Tools"}
        )
        orbit_profile.display_name = "Orbit Tools"
        orbit_profile.bio = "Building open indexing and backfill infrastructure for Solana teams."
        orbit_profile.website = REPO_URL
        orbit_profile.save()

        orbit.name = "Orbit Tools"
        orbit.description = (
            "Open-source Solana indexing and backfill toolkit. Reads program accounts, "
            "persists a durable cursor and exposes a simple status page for teams that "
            "need reliable on-chain data without building their own pipeline."
        )
        orbit.website = REPO_URL
        orbit.category = dev_tooling
        orbit.token_mint = ""  # clear the test Mainnet link; keep the Devnet launch
        orbit.application_status = ApplicationStatus.APPROVED
        orbit.save(
            update_fields=[
                "name",
                "description",
                "website",
                "category",
                "token_mint",
                "application_status",
                "updated_at",
            ]
        )

        # Showcase criteria spec + hosted reference + uploaded evidence PDF.
        spec = normalise_spec(
            {
                "schema": 1,
                "deliverables": [
                    {
                        "id": "indexer-v1",
                        "label": "Indexer v1: durable cursor, backfill and public status page",
                        "description": (
                            "Ship the Node indexer with account-state reads, durable "
                            "cursor, outage backfill and a public status page."
                        ),
                        "required": True,
                        "evidence_types": ["pdf", "github_repository"],
                        "predicates": [
                            {
                                "type": "evidence.present",
                                "evidence_type": "pdf",
                                "label": "Evidence PDF is present",
                            },
                            {
                                "type": "document.contains_text",
                                "evidence_type": "pdf",
                                "label": "PDF describes Orbit Tools delivery",
                                "args": {"required": "Orbit Tools"},
                            },
                        ],
                    }
                ],
            }
        )
        validate_spec(spec)
        criteria_hash = spec_hash(spec)

        milestone = orbit.milestones.order_by("created_at").first()
        roadmap = orbit.roadmaps.order_by("order", "created_at").first()
        if milestone is not None:
            if roadmap is None:
                roadmap = orbit.roadmaps.create(
                    title="Indexer delivery",
                    description="Core indexing infrastructure and Devnet public status surface.",
                    order=1,
                    created_by=orbit_founder,
                )
            roadmap.title = "Indexer delivery"
            roadmap.description = (
                "Core indexing infrastructure, reliable backfill and a public status surface."
            )
            roadmap.save(update_fields=["title", "description", "updated_at"])

            milestone.title = "Indexer v1: durable cursor + backfill"
            milestone.description = (
                "Deliver the Node 22 indexer with account-state reads, deduplicated "
                "snapshots, a durable processed-signature cursor, outage backfill and "
                "a public status page on Solana Devnet."
            )
            milestone.roadmap = roadmap
            milestone.criteria_uri = CRITERIA_URL
            milestone.criteria_hash = criteria_hash
            milestone.criteria_spec = spec
            milestone.criteria_spec_schema_version = 1
            milestone.save(
                update_fields=[
                    "title",
                    "description",
                    "roadmap",
                    "criteria_uri",
                    "criteria_hash",
                    "criteria_spec",
                    "criteria_spec_schema_version",
                    "updated_at",
                ]
            )
            if milestone.criteria_template_id:
                template = VerificationCriteria.objects.get(pk=milestone.criteria_template_id)
                template.criteria_uri = CRITERIA_URL
                template.criteria_hash = criteria_hash
                template.spec = spec
                template.spec_schema_version = 1
                template.save(
                    update_fields=[
                        "criteria_uri",
                        "criteria_hash",
                        "spec",
                        "spec_schema_version",
                        "updated_at",
                    ]
                )

            submission = milestone.submissions.order_by("round").first()
            if submission is not None:
                pdf = _pdf_bytes()
                digest = hashlib.sha256(pdf).digest()
                base = "http://localhost:8000"
                upload = (
                    evidence_models.EvidenceUpload.objects.filter(
                        milestone=milestone, original_filename=UPLOAD_FILENAME
                    )
                    .order_by("-created_at")
                    .first()
                )
                if upload is None:
                    upload = evidence_models.EvidenceUpload(
                        id=uuid.uuid4(),
                        milestone=milestone,
                    )
                upload.milestone = milestone
                upload.uploaded_by = orbit_founder
                upload.original_filename = UPLOAD_FILENAME
                upload.content_type = "application/pdf"
                upload.size_bytes = len(pdf)
                upload.sha256 = digest
                upload.evidence_type = evidence_models.EvidenceType.PDF
                upload.uri = f"{base}/api/evidence/u/{upload.id}/"
                upload.file.save(UPLOAD_FILENAME, ContentFile(pdf), save=False)
                upload.save()

                evidence = submission.evidence.order_by("created_at").first()
                if evidence is None:
                    evidence = evidence_models.Evidence.objects.create(
                        submission=submission,
                        kind="file",
                        evidence_type="pdf",
                        uri=upload.uri,
                        sha256=digest,
                        content_type="application/pdf",
                        size_bytes=len(pdf),
                        upload=upload,
                    )
                else:
                    evidence.upload = upload
                    evidence.kind = "file"
                    evidence.evidence_type = "pdf"
                    evidence.uri = upload.uri
                    evidence.sha256 = digest
                    evidence.content_type = "application/pdf"
                    evidence.size_bytes = len(pdf)
                    evidence.save(
                        update_fields=[
                            "upload",
                            "kind",
                            "evidence_type",
                            "uri",
                            "sha256",
                            "content_type",
                            "size_bytes",
                            "updated_at",
                        ]
                    )
                repo_uri = REPO_URL
                repo_evidence = submission.evidence.filter(uri=repo_uri).first()
                if repo_evidence is None:
                    evidence_models.Evidence.objects.create(
                        submission=submission,
                        kind="repo",
                        evidence_type="github_repository",
                        uri=repo_uri,
                        sha256=hashlib.sha256(repo_uri.encode()).digest(),
                        content_type="text/html",
                        size_bytes=0,
                    )
                submission.evidence_uri = upload.uri
                submission.evidence_hash = digest
                submission.criteria_uri = CRITERIA_URL
                submission.criteria_hash = criteria_hash
                submission.save(
                    update_fields=[
                        "evidence_uri",
                        "evidence_hash",
                        "criteria_uri",
                        "criteria_hash",
                        "updated_at" if hasattr(submission, "updated_at") else "round",
                    ]
                )
                try:
                    proof_services.run_validation(evidence, force=False)
                except Exception:
                    pass

            comments = [
                "Verified the Devnet indexer transaction and evidence bundle. Cursor durability and backfill match the published criteria.",
                "Independent review complete: evidence hash, program account and repository link checked. No conflicts declared.",
            ]
            for review, comment in zip(
                milestone.reviews.order_by("created_at"), comments
            ):
                # Reviews are append-only by model guard; this is a demo-data
                # curation command, so update the seeded rows at the queryset level.
                Review.objects.filter(pk=review.pk).update(
                    comment=comment, criteria_hash=criteria_hash
                )

        # Update the latest confirmed Devnet launch copy (metadata JSON reads these fields).
        launch = orbit.launches.filter(status="confirmed").order_by("-created_at").first()
        if launch is not None:
            launch.name = "Orbit Tools"
            launch.symbol = "ORBIT"
            launch.description = "Orbit Tools Devnet demo token for the Trystsol launch adapter."
            launch.save(update_fields=["name", "symbol", "description", "updated_at"])

        # Polish the pending tokenomics plan for the admin moderation queue.
        pending_plan = TokenomicsPlan.objects.filter(
            project=orbit, status=PlanStatus.PENDING
        ).order_by("-created_at").first()
        if pending_plan is not None:
            pending_plan.notes = (
                "Founder update for the post-launch treasury plan: team allocation vests "
                "linearly after a 90-day cliff. Pending admin review."
            )
            pending_plan.save(update_fields=["notes", "updated_at"])

        # Repurpose three onchain-registered E2E projects as distinct demo records.
        secondary = [
            {
                "source_slug": "orbit-tools-devnet-e2e-9",
                "slug": "lumen-pay",
                "name": "Lumen Pay",
                "description": (
                    "Stablecoin checkout and subscription rails for small merchants on Solana. "
                    "One integration for payments, receipts and payout status without holding funds."
                ),
                "category": payments,
                "founder": ("Ada Nwosu", "Payments operator building simpler stablecoin checkout for small merchants."),
                "roadmaps": [
                    ("Pilot merchants", "Onboard five merchants in a controlled Devnet pilot."),
                    ("Mainnet readiness", "Security review, payout reconciliation and compliance checklist."),
                ],
            },
            {
                "source_slug": "orbit-tools-devnet-e2e-8",
                "slug": "tidewater",
                "name": "Tidewater",
                "description": (
                    "Transparent on-chain treasury workspace for DAOs and startups: "
                    "approval policies, runway views and scheduled payouts with public receipts."
                ),
                "category": treasury_cat,
                "founder": ("Miguel Santos", "Treasury operations lead for DAOs and early-stage crypto teams."),
                "roadmaps": [
                    ("Treasury controls", "Policy approvals and auditable payout runs."),
                    ("Design partners", "Pilot with three DAO treasuries and publish case studies."),
                ],
            },
            {
                "source_slug": "orbit-tools-devnet-e2e-7",
                "slug": "kestrel",
                "name": "Kestrel",
                "description": (
                    "A transaction explainer for Solana wallets. Shows what a signature will "
                    "actually do — program, accounts, authority changes — before you approve."
                ),
                "category": security,
                "founder": ("Priya Raman", "Security engineer working on wallet safety and transaction transparency."),
                "roadmaps": [
                    ("Transaction decoder", "Decode common instructions and highlight authority changes."),
                    ("Wallet integration", "Embed preview inside a wallet approval screen."),
                ],
            },
        ]
        for item in secondary:
            project = Project.objects.filter(slug=item["source_slug"]).first()
            if project is None:
                project = Project.objects.filter(slug=item["slug"]).first()
            if project is None:
                continue
            founder = _founder(*item["founder"])
            project.slug = item["slug"]
            project.name = item["name"]
            project.description = item["description"]
            project.category = item["category"]
            project.website = ""
            project.deployment_url = ""
            project.token_mint = ""
            project.devnet_token_mint = ""
            project.treasury_wallet = ""
            project.founder = founder
            project.application_status = ApplicationStatus.APPROVED
            project.save()
            # Hide old E2E verified milestones from the public page without
            # deleting append-only review/chain records (R=1 is internal only).
            project.milestones.update(required_approvals=1)
            project.roadmaps.all().delete()
            project.roadmaps.create(
                title=item["roadmaps"][0][0],
                description=item["roadmaps"][0][1],
                order=1,
                created_by=founder,
            )
            project.roadmaps.create(
                title=item["roadmaps"][1][0],
                description=item["roadmaps"][1][1],
                order=2,
                created_by=founder,
            )

        # Hide remaining E2E artifacts and the early test project from Explore.
        curated = {MAIN_SLUG, "lumen-pay", "tidewater", "kestrel", "solscribe"}
        hidden = Project.objects.filter(application_status=ApplicationStatus.APPROVED).exclude(slug__in=curated)
        for project in hidden:
            project.application_status = ApplicationStatus.DRAFT
            project.review_notes = "Archived test artifact, hidden from the demo Explore feed."
            project.save(update_fields=["application_status", "review_notes", "updated_at"])

        # Seed one submitted application for the admin review queue.
        if not Project.objects.filter(slug="solscribe").exists():
            sol_founder = _founder(
                "Noah Kim",
                "Indie founder building subscription billing tools on Solana.",
            )
            Project.objects.create(
                founder=sol_founder,
                name="Solscribe",
                slug="solscribe",
                description=(
                    "Subscription billing on Solana: recurring USDC payments with on-chain "
                    "receipts, dunning and a simple customer portal for indie SaaS and creator tools."
                ),
                website="",
                category=payments,
                application_status=ApplicationStatus.SUBMITTED,
            )
        else:
            sol_project = Project.objects.get(slug="solscribe")
            sol_project.application_status = ApplicationStatus.SUBMITTED
            sol_project.save(update_fields=["application_status", "updated_at"])

        self.stdout.write(self.style.SUCCESS("Demo showcase curated for local pitch."))
