from cryptography.fernet import Fernet
from django.contrib.auth import get_user_model
from django.test import override_settings
from rest_framework.test import APITestCase

from core.models import Organization, Plan


User = get_user_model()
TEST_KEY = Fernet.generate_key().decode()


@override_settings(
    FIELD_ENCRYPTION_KEY=TEST_KEY,
    APP_PUBLIC_URL="https://app.example.com",
    API_PUBLIC_URL="https://api.example.com",
)
class WhatsAppConfigurationTests(APITestCase):
    def setUp(self):
        plan = Plan.objects.create(slug="whatsapp-config", name="WhatsApp")
        self.organization = Organization.objects.create(
            name="Example Workspace",
            slug="example-workspace",
            plan=plan,
            status="active",
        )
        self.owner = User.objects.create_user(
            username="owner",
            email="owner@example.com",
            password="long-test-password",
            role="superadmin",
            organization=self.organization,
        )
        self.admin = User.objects.create_user(
            username="admin",
            email="admin@example.com",
            password="long-test-password",
            role="admin",
            organization=self.organization,
        )
        self.credentials = {
            "access_token": "token",
            "app_secret": "secret",
            "app_id": "123",
            "waba_id": "456",
            "phone_number_id": "789",
            "webhook_verify_token": "verify-token",
        }

    def test_admin_cannot_replace_credentials(self):
        self.client.force_authenticate(self.admin)
        response = self.client.patch(
            "/api/whatsapp/config/",
            {"credentials": self.credentials},
            format="json",
        )
        self.assertEqual(response.status_code, 403)

    def test_owner_can_save_credentials_without_reading_them_back(self):
        self.client.force_authenticate(self.owner)
        response = self.client.patch(
            "/api/whatsapp/config/",
            {"credentials": self.credentials, "graph_api_version": "v26.0"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data["credentials_configured"])
        self.assertNotIn("credentials", response.data)

        detail = self.client.get("/api/whatsapp/config/")
        self.assertEqual(
            detail.data["provider"]["webhook_url"],
            "https://api.example.com/api/whatsapp/webhook/example-workspace/",
        )
