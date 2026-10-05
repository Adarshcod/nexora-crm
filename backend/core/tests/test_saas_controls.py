import hashlib
import io
import json
import tempfile
import zipfile
from unittest.mock import patch

from cryptography.fernet import Fernet
from django.contrib.auth import get_user_model
from django.test import override_settings
from rest_framework.test import APITestCase

from campaigns.models import Campaign, WAAutomationRule, WAAutomationRun, WATemplate, WhatsAppIntegration
from campaigns.services.automation import enqueue_automation_rules
from campaigns.tasks import send_automation_run
from core.models import BackupRecord, LegalAcceptance, Organization, Plan, Subscription
from core.tasks import build_backup
from leads.models import Lead


User = get_user_model()
TEST_KEY = Fernet.generate_key().decode()


@override_settings(FIELD_ENCRYPTION_KEY=TEST_KEY)
class TenantIsolationTests(APITestCase):
    def setUp(self):
        self.plan = Plan.objects.create(slug="isolation", name="Isolation", max_users=20)
        self.alpha = Organization.objects.create(name="Alpha", slug="alpha", plan=self.plan, status="active")
        self.beta = Organization.objects.create(name="Beta", slug="beta", plan=self.plan, status="active")
        self.owner = User.objects.create_user(username="alpha-owner", email="alpha@example.com", password="safe-password-123", role="superadmin", organization=self.alpha)
        self.other = User.objects.create_user(username="beta-owner", email="beta@example.com", password="safe-password-123", role="superadmin", organization=self.beta)
        self.alpha_lead = Lead.objects.create(organization=self.alpha, name="Alpha lead", phone="+919111111111")
        self.beta_lead = Lead.objects.create(organization=self.beta, name="Beta lead", phone="+919111111111")
        self.alpha_template = WATemplate.objects.create(organization=self.alpha, name="alpha_template", display_name="Alpha template", status="APPROVED", body_text="Hello", created_by=self.owner)
        beta_template = WATemplate.objects.create(organization=self.beta, name="beta_template", display_name="Beta template", status="APPROVED", body_text="Hello", created_by=self.other)
        Campaign.objects.create(organization=self.alpha, name="Alpha campaign", template=self.alpha_template, created_by=self.owner)
        Campaign.objects.create(organization=self.beta, name="Beta campaign", template=beta_template, created_by=self.other)
        self.client.force_authenticate(self.owner)

    def test_list_and_detail_endpoints_do_not_cross_tenant_boundary(self):
        leads = self.client.get("/api/leads/")
        self.assertEqual(leads.status_code, 200)
        self.assertEqual([row["name"] for row in leads.data["results"]], ["Alpha lead"])
        self.assertEqual(self.client.get(f"/api/leads/{self.beta_lead.id}/").status_code, 404)
        campaigns = self.client.get("/api/campaigns/")
        self.assertEqual(campaigns.status_code, 200)
        self.assertEqual([row["name"] for row in campaigns.data["results"]], ["Alpha campaign"])
        users = self.client.get("/api/users/")
        self.assertEqual({row["email"] for row in users.data["results"]}, {self.owner.email})

    def test_foreign_template_and_lead_are_rejected_on_campaign_create(self):
        response = self.client.post("/api/campaigns/", {"name": "Attack", "template": WATemplate.objects.get(organization=self.beta).id, "leads": [self.beta_lead.id]}, format="json")
        self.assertEqual(response.status_code, 400)


class OnboardingAndPasswordResetTests(APITestCase):
    def setUp(self):
        self.plan = Plan.objects.create(slug="starter-test", name="Starter test", is_public=True)

    @override_settings(TERMS_VERSION="2026-10", PRIVACY_VERSION="2026-10")
    def test_onboarding_creates_isolated_owner_subscription_and_legal_evidence(self):
        response = self.client.post("/api/onboarding/register/", {"company_name": "Acme North", "first_name": "A", "last_name": "Owner", "email": "owner@acme.test", "password": "safe-password-123", "accept_terms": True, "accept_privacy": True}, format="json")
        self.assertEqual(response.status_code, 201)
        user = User.objects.get(email="owner@acme.test")
        self.assertEqual(user.role, "superadmin")
        self.assertIsNotNone(user.organization_id)
        self.assertTrue(Subscription.objects.filter(organization=user.organization).exists())
        self.assertEqual(LegalAcceptance.objects.filter(user=user).count(), 2)

    @override_settings(TERMS_VERSION="", PRIVACY_VERSION="")
    def test_onboarding_fails_closed_without_published_legal_versions(self):
        response = self.client.post("/api/onboarding/register/", {"company_name": "Blocked", "first_name": "A", "last_name": "B", "email": "blocked@example.com", "password": "safe-password-123", "accept_terms": True, "accept_privacy": True}, format="json")
        self.assertEqual(response.status_code, 503)

    @override_settings(APP_PUBLIC_URL="https://crm.example.com")
    @patch("core.views.send_password_reset_email.delay")
    def test_password_reset_request_does_not_reveal_account_existence(self, delay):
        plan = self.plan
        organization = Organization.objects.create(name="Reset", slug="reset", plan=plan, status="active")
        user = User.objects.create_user(username="reset", email="reset@example.com", password="safe-password-123", role="admin", organization=organization)
        with self.captureOnCommitCallbacks(execute=True):
            existing = self.client.post("/api/password-reset/request/", {"email": user.email}, format="json")
        missing = self.client.post("/api/password-reset/request/", {"email": "missing@example.com"}, format="json")
        self.assertEqual(existing.status_code, missing.status_code)
        self.assertEqual(existing.data, missing.data)
        delay.assert_called_once()


@override_settings(MEDIA_ROOT=tempfile.gettempdir())
class BackupAndBillingTests(APITestCase):
    def setUp(self):
        self.plan = Plan.objects.create(slug="backup", name="Backup", stripe_price_id="price_test")
        self.organization = Organization.objects.create(name="Backup Co", slug="backup-co", plan=self.plan, status="active")
        self.other = Organization.objects.create(name="Other Co", slug="other-co", plan=self.plan, status="active")
        self.owner = User.objects.create_user(username="backup-owner", email="backup@example.com", password="safe-password-123", role="superadmin", organization=self.organization)
        Lead.objects.create(organization=self.organization, name="Included", phone="+919222222222")
        Lead.objects.create(organization=self.other, name="Excluded", phone="+919333333333")

    def test_backup_archive_contains_only_requesting_tenant(self):
        job = BackupRecord.objects.create(organization=self.organization, requested_by=self.owner)
        build_backup(job.id)
        job.refresh_from_db()
        with job.file.open("rb") as source:
            content = source.read()
        self.assertEqual(hashlib.sha256(content).hexdigest(), job.checksum)
        with zipfile.ZipFile(io.BytesIO(content)) as archive:
            payload = json.loads(archive.read("nexora-data.json"))
        self.assertEqual([lead["name"] for lead in payload["leads"]], ["Included"])

    @override_settings(STRIPE_SECRET_KEY="sk_test", STRIPE_WEBHOOK_SECRET="whsec_test")
    @patch("core.views.stripe.Webhook.construct_event")
    def test_signed_checkout_webhook_activates_exact_workspace(self, construct):
        construct.return_value = {"type": "checkout.session.completed", "data": {"object": {"customer": "cus_test", "subscription": "sub_test", "metadata": {"organization_id": str(self.organization.id), "plan_id": str(self.plan.id)}}}}
        response = self.client.post("/api/webhooks/stripe/", data=b"{}", content_type="application/json", HTTP_STRIPE_SIGNATURE="signed")
        self.assertEqual(response.status_code, 200)
        self.organization.refresh_from_db()
        self.assertEqual(self.organization.stripe_customer_id, "cus_test")
        self.assertEqual(self.other.stripe_customer_id, "")


@override_settings(FIELD_ENCRYPTION_KEY=TEST_KEY)
class AutomationSafetyTests(APITestCase):
    def setUp(self):
        plan = Plan.objects.create(slug="automation", name="Automation")
        self.organization = Organization.objects.create(name="Automation", slug="automation", plan=plan, status="active")
        self.user = User.objects.create_user(username="automation-owner", email="automation@example.com", password="safe-password-123", role="superadmin", organization=self.organization)
        self.template = WATemplate.objects.create(organization=self.organization, name="welcome", display_name="Welcome", status="APPROVED", body_text="Hello", created_by=self.user)
        self.rule = WAAutomationRule.objects.create(organization=self.organization, name="Welcome", trigger="lead_created", template=self.template, created_by=self.user)
        self.lead = Lead.objects.create(organization=self.organization, name="No consent", phone="+919444444444", whatsapp_opt_in=False)
        WhatsAppIntegration.objects.create(organization=self.organization, is_enabled=True)

    @patch("campaigns.tasks.send_automation_run.delay")
    def test_enqueue_is_idempotent_and_send_skips_without_consent(self, delay):
        first = enqueue_automation_rules(trigger="lead_created", lead_id=self.lead.id, event_key="lead:test:created")
        second = enqueue_automation_rules(trigger="lead_created", lead_id=self.lead.id, event_key="lead:test:created")
        self.assertEqual((first, second), (1, 0))
        run = WAAutomationRun.objects.get(event_key="lead:test:created")
        send_automation_run.run(run.id)
        run.refresh_from_db()
        self.assertEqual(run.status, WAAutomationRun.Status.SKIPPED)
        self.assertIn("consent", run.error_reason.lower())
