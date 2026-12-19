from __future__ import annotations

import logging

from celery import shared_task
from django.conf import settings

from apps.milestones.models import MilestoneSubmission

from . import services

logger = logging.getLogger(__name__)


def _maybe_prepare_automation(submission) -> dict | None:
    if not getattr(settings, "AUTOMATION_AUTO_VERDICT", True):
        return None
    try:
        from . import automation

        decision = automation.maybe_prepare_automated_verdicts(submission)
        return decision.as_dict() if decision is not None else None
    except Exception:  # automation must not break validation
        logger.exception(
            "automated_verdict_prepare_failed",
            extra={"submission": str(submission.id)},
        )
        return None


@shared_task
def validate_submission_task(submission_id: str, force: bool = False) -> dict:
    submission = MilestoneSubmission.objects.get(pk=submission_id)
    validations = services.validate_submission(submission, force=force)
    evaluation = None
    if getattr(settings, "CRITERIA_EVALUATOR_AUTO_RUN", True):
        try:
            evaluation = services.run_criteria_evaluation(submission, force=force)
        except Exception:  # shadow evaluation must not break validation
            logger.exception(
                "criteria_evaluation_failed",
                extra={"submission": str(submission.id)},
            )
    automation_decision = _maybe_prepare_automation(submission) if evaluation else None
    logger.info(
        "proof_engine_validated",
        extra={
            "submission": str(submission.id),
            "validations": len(validations),
            "force": force,
            "criteria_evaluation": str(evaluation.id) if evaluation else None,
            "automation_allowed": bool(
                automation_decision and automation_decision.get("allowed")
            ),
        },
    )
    return {
        "submission_id": str(submission.id),
        "validations": [str(item.id) for item in validations],
        "criteria_evaluation": str(evaluation.id) if evaluation else None,
        "automation": automation_decision,
    }


@shared_task
def evaluate_criteria_task(submission_id: str, force: bool = False) -> dict:
    submission = MilestoneSubmission.objects.get(pk=submission_id)
    evaluation = services.run_criteria_evaluation(submission, force=force)
    automation_decision = _maybe_prepare_automation(submission) if evaluation else None
    return {
        "submission_id": str(submission.id),
        "criteria_evaluation": str(evaluation.id) if evaluation else None,
        "automation": automation_decision,
    }
