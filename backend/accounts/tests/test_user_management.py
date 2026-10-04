from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase


User = get_user_model()


class UserManagementTests(APITestCase):
    def setUp(self):
        self.superadmin = User.objects.create_user(
            username="root-admin",
            email="root@example.com",
            password="test-password-123",
            role=User.Role.SUPERADMIN,
        )
        self.admin = User.objects.create_user(
            username="operator",
            email="operator@example.com",
            password="test-password-123",
            role=User.Role.ADMIN,
        )

    def test_superadmin_api_always_creates_admin(self):
        self.client.force_authenticate(self.superadmin)
        response = self.client.post(
            "/api/users/",
            {
                "username": "new-user",
                "email": "new-user@example.com",
                "first_name": "New",
                "last_name": "Admin",
                "password": "test-password-123",
                "role": "superadmin",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(User.objects.get(email="new-user@example.com").role, User.Role.ADMIN)

    def test_admin_cannot_manage_users(self):
        self.client.force_authenticate(self.admin)
        response = self.client.get("/api/users/")
        self.assertEqual(response.status_code, 403)

    def test_superadmin_cannot_be_deactivated_through_api(self):
        second_root = User.objects.create_user(
            username="second-root",
            email="second-root@example.com",
            password="test-password-123",
            role=User.Role.SUPERADMIN,
        )
        self.client.force_authenticate(self.superadmin)
        response = self.client.delete(f"/api/users/{second_root.id}/")
        self.assertEqual(response.status_code, 400)
        second_root.refresh_from_db()
        self.assertTrue(second_root.is_active)
