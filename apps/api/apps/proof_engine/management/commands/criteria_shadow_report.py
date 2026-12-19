"""Run structured criteria evaluation in shadow mode and report agreement.

The command never changes a milestone outcome. It is meant to collect evidence
about how a deterministic evaluator compares with human review before any
automation is allowed to finalise a verdict.

    python manage.py criteria_shadow_report
    python manage.py criteria_shadow_report --dry-run
    python manage.py criteria_shadow_report --force --limit 20
"""

from __future__ import annotations

from collections import Counter

from django.core.management.base import BaseCommand

from apps.milestones.models import Milestone
from apps.proof_engine import services


class Command(BaseCommand):
    help = "Evaluate structured criteria in shadow mode and summarise agreement."

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Use existing evaluations only; do not create new records.",
        )
        parser.add_argument(
            "--force",
            action="store_true",
            help="Append a fresh evaluation even when an identical one exists.",
        )
        parser.add_argument(
            "--limit",
            type=int,
            default=0,
            help="Maximum number of milestones to inspect (0 means all).",
        )

    def handle(self, *args, **options):
        queryset = (
            Milestone.objects.exclude(criteria_spec={})
            .filter(submissions__isnull=False)
            .distinct()
            .order_by("created_at")
        )
        if options["limit"]:
            queryset = queryset[: options["limit"]]

        counts = Counter()
        rows = []
        for milestone in queryset:
            submission = milestone.submissions.order_by("-round").first()
            evaluation = services.latest_criteria_evaluation(submission)
            error = ""
            if not options["dry_run"]:
                try:
                    evaluation = services.run_criteria_evaluation(
                        submission, force=options["force"]
                    )
                except Exception as exc:  # report and continue with other projects
                    error = f"{type(exc).__name__}: {exc}"
            shadow = services.shadow_comparison(milestone, evaluation)
            machine = evaluation.recommendation if evaluation else "none"
            human = shadow["human_outcome"]
            agreement = shadow["agreement"]

            counts["total"] += 1
            counts[f"machine:{machine}"] += 1
            counts[f"human:{human}"] += 1
            if agreement is True:
                counts["agree"] += 1
            elif agreement is False:
                counts["disagree"] += 1
            else:
                counts["pending"] += 1
            if error:
                counts["errors"] += 1

            rows.append(
                {
                    "project": milestone.project.slug,
                    "milestone": milestone.title[:40],
                    "round": submission.round,
                    "machine": machine,
                    "human": human,
                    "agreement": agreement,
                    "error": error,
                }
            )

        for row in rows:
            marker = (
                "agree"
                if row["agreement"] is True
                else ("disagree" if row["agreement"] is False else "pending")
            )
            line = (
                f"{row['project']} | {row['milestone']} | round {row['round']} | "
                f"machine={row['machine']} human={row['human']} [{marker}]"
            )
            if row["error"]:
                line += f" | ERROR {row['error']}"
            self.stdout.write(line)

        self.stdout.write("")
        self.stdout.write(f"Milestones inspected: {counts['total']}")
        self.stdout.write(
            "Machine: "
            f"verify={counts['machine:verify']} "
            f"reject={counts['machine:reject']} "
            f"inconclusive={counts['machine:inconclusive']} "
            f"none={counts['machine:none']}"
        )
        self.stdout.write(
            "Human: "
            f"verify={counts['human:verify']} "
            f"reject={counts['human:reject']} "
            f"pending={counts['human:pending']}"
        )
        self.stdout.write(
            f"Agreement: agree={counts['agree']} disagree={counts['disagree']} "
            f"pending={counts['pending']} errors={counts['errors']}"
        )
