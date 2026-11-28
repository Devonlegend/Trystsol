from __future__ import annotations

import logging

from celery import shared_task

from apps.projects.models import Project

from . import services

logger = logging.getLogger(__name__)


@shared_task
def collect_project_task(project_id: str) -> dict:
    project = Project.objects.get(pk=project_id)
    metrics = services.collect_project(project)
    logger.info(
        "project_pulse_project_complete",
        extra={"project": str(project.id), "metrics": len(metrics)},
    )
    return {"project_id": str(project.id), "metrics": len(metrics)}


@shared_task
def run_project_pulse(limit: int = 100) -> dict:
    metrics = services.collect_all(limit=limit)
    logger.info(
        "project_pulse_complete",
        extra={"metrics": len(metrics), "limit": limit},
    )
    return {"metrics": len(metrics), "limit": limit}
