from django.core.exceptions import ValidationError
from django.test import TestCase

from apps.accounts.models import User, UserRole
from apps.preflight.models import WalletLabel, WalletRole
from apps.preflight.services import active_labels
from apps.projects.models import Project

WALLET = "9xQeWvG816bUx9EPjHmaT23yvVM2ZWbrrpZb9PusVFin"


class WalletLabelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(role=UserRole.FOUNDER, display_name="Orbit")
        self.project = Project.objects.create(
            founder=self.user,
            name="Orbit",
            slug="orbit",
            description="A project with declared wallets.",
        )

    def test_label_is_append_only(self):
        label = WalletLabel.objects.create(
            project=self.project,
            wallet=WALLET,
            role=WalletRole.TEAM,
            declared_by=self.user,
        )
        label.note = "changed"
        with self.assertRaises(ValidationError):
            label.save()
        with self.assertRaises(ValidationError):
            label.delete()

    def test_correction_is_a_new_label_and_old_one_is_inactive(self):
        first = WalletLabel.objects.create(
            project=self.project,
            wallet=WALLET,
            role=WalletRole.TEAM,
            declared_by=self.user,
        )
        second = WalletLabel.objects.create(
            project=self.project,
            wallet=WALLET,
            role=WalletRole.TREASURY,
            declared_by=self.user,
            supersedes=first,
        )
        active = active_labels(self.project)
        self.assertEqual([label.id for label in active], [second.id])

    def test_cross_project_supersede_is_rejected(self):
        other = Project.objects.create(
            founder=self.user,
            name="Other",
            slug="other",
            description="Another project.",
        )
        first = WalletLabel.objects.create(
            project=self.project, wallet=WALLET, role=WalletRole.TEAM
        )
        replacement = WalletLabel(
            project=other,
            wallet=WALLET,
            role=WalletRole.TEAM,
            supersedes=first,
        )
        with self.assertRaises(ValidationError):
            replacement.clean()
