from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from core.models import Organization, Plan
from leads.models import Lead

User = get_user_model()


class LeadVisibilityTests(APITestCase):
    def setUp(self):
        plan = Plan.objects.create(slug="lead-tests", name="Lead tests")
        self.organization = Organization.objects.create(
            name="Lead tests", slug="lead-tests", plan=plan, status="active"
        )
        self.admin = User.objects.create_user(
            username="lead-admin",
            email="lead-admin@example.com",
            password="test-password",
            role="admin",
            organization=self.organization,
        )
        self.second_admin = User.objects.create_user(
            username="lead-owner",
            email="lead-owner@example.com",
            password="test-password",
            role="admin",
            organization=self.organization,
        )
        Lead.objects.create(
            organization=self.organization,
            name="Manual lead",
            phone="+919111111111",
            source=Lead.Source.MANUAL,
        )
        Lead.objects.create(
            organization=self.organization,
            name="Website lead",
            phone="+919222222222",
            source=Lead.Source.WEBSITE,
            assigned_to=self.second_admin,
        )
        Lead.objects.create(
            organization=self.organization,
            name="Excel lead",
            phone="+919333333333",
            source=Lead.Source.IMPORT,
        )

    def test_admin_sees_every_lead_and_source_classification(self):
        self.client.force_authenticate(self.admin)
        response = self.client.get("/api/leads/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 3)
        self.assertEqual(
            {lead["source"] for lead in response.data["results"]},
            {Lead.Source.MANUAL, Lead.Source.WEBSITE, Lead.Source.IMPORT},
        )

    def test_source_filter_and_shared_admin_visibility(self):
        self.client.force_authenticate(self.admin)
        response = self.client.get("/api/leads/?source=website")
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["name"], "Website lead")

        self.client.force_authenticate(self.second_admin)
        response = self.client.get("/api/leads/")
        self.assertEqual(response.data["count"], 3)
