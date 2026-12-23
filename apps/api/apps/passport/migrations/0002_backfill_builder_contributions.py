from django.db import migrations


def backfill_contributions(apps, schema_editor):
    BuilderContribution = apps.get_model("passport", "BuilderContribution")
    Milestone = apps.get_model("milestones", "Milestone")
    Review = apps.get_model("reviews", "Review")

    verified = (
        Milestone.objects.filter(status="verified", required_approvals__gte=2)
        .select_related("project")
        .order_by("created_at")
    )
    for milestone in verified.iterator():
        reviews = list(Review.objects.filter(milestone_id=milestone.id).only("created_at"))
        verified_at = max(
            (review.created_at for review in reviews),
            default=milestone.updated_at,
        )
        BuilderContribution.objects.get_or_create(
            builder_id=milestone.project.founder_id,
            milestone_id=milestone.id,
            role="founder",
            defaults={
                "project_id": milestone.project_id,
                "source": "verified_milestone",
                "verified_at": verified_at,
                "chain_signature": milestone.chain_signature,
                "chain_slot": milestone.chain_slot,
            },
        )


def noop(apps, schema_editor):
    pass


class Migration(migrations.Migration):

    dependencies = [
        ("passport", "0001_initial"),
        ("reviews", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(backfill_contributions, noop),
    ]
