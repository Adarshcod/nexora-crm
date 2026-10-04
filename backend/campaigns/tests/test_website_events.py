import hashlib
import hmac
import json
import time
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import override_settings
from rest_framework.test import APITestCase

from campaigns.models import WebsiteLeadEvent
from leads.models import Activity, Lead

User = get_user_model()


@override_settings(
    WEBSITE_EVENTS_SHARED_SECRET="test-secret-that-is-not-for-production",
    WEBSITE_EVENT_ALLOWED_HOSTS=["example.com"],
)
class WebsiteEventIngestTests(APITestCase):
    url = "/api/integrations/website-leads/"

    def signed_headers(self, body, event_id="event-test-0001", timestamp=None):
        timestamp = str(timestamp or int(time.time()))
        canonical = timestamp.encode() + b"." + event_id.encode() + b"." + body
        signature = hmac.new(
            b"test-secret-that-is-not-for-production", canonical, hashlib.sha256
        ).hexdigest()
        return {
            "HTTP_X_NEXORA_EVENT_ID": event_id,
            "HTTP_X_NEXORA_TIMESTAMP": timestamp,
            "HTTP_X_NEXORA_SIGNATURE": f"v1={signature}",
        }

    @patch("campaigns.tasks.send_website_event_alert.delay")
    def test_accepts_upserts_and_deduplicates_signed_event(self, mocked_delay):
        payload = {
            "schema_version": "1.0",
            "source": "example.com",
            "source_url": "https://example.com/courses/automation",
            "contact": {
                "name": "Test Lead",
                "email": "lead@example.com",
                "phone": "9876543210",
                "city": "Delhi",
            },
            "details": {"course_name": "Robotics"},
            "event_id": "event-test-0001",
            "event_type": "course_enquiry",
            "reference_id": "course-1",
            "occurred_at": "2026-09-04T10:00:00Z",
        }
        body = json.dumps(payload, separators=(",", ":")).encode()
        headers = self.signed_headers(body)
        with self.captureOnCommitCallbacks(execute=True):
            first = self.client.generic("POST", self.url, body, "application/json", **headers)
        with self.captureOnCommitCallbacks(execute=True):
            second = self.client.generic("POST", self.url, body, "application/json", **headers)

        self.assertEqual(first.status_code, 202)
        self.assertEqual(second.status_code, 200)
        self.assertEqual(WebsiteLeadEvent.objects.count(), 1)
        lead = Lead.objects.get(phone="+919876543210")
        self.assertEqual(lead.source, Lead.Source.WEBSITE)
        self.assertTrue(
            lead.activities.filter(action_type=Activity.ActionType.WEBSITE_ACTIVITY).exists()
        )
        self.assertEqual(mocked_delay.call_count, 2)

    def test_rejects_invalid_signature(self):
        body = b'{"event_type":"contact_enquiry"}'
        headers = self.signed_headers(body)
        headers["HTTP_X_NEXORA_SIGNATURE"] = "v1=wrong"
        response = self.client.generic("POST", self.url, body, "application/json", **headers)
        self.assertEqual(response.status_code, 401)

    @patch("campaigns.tasks.send_website_event_alert.delay")
    def test_creates_visible_lead_for_event_without_phone(self, mocked_delay):
        payload = {
            "schema_version": "1.0",
            "source": "example.com",
            "source_url": "https://example.com/contact",
            "contact": {"name": "Email Only", "email": "email@example.com", "phone": ""},
            "details": {"message": "Please call me"},
            "event_id": "event-test-0002",
            "event_type": "contact_enquiry",
            "reference_id": "contact-2",
            "occurred_at": "2026-09-04T10:00:00Z",
        }
        body = json.dumps(payload, separators=(",", ":")).encode()
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.generic(
                "POST", self.url, body, "application/json",
                **self.signed_headers(body, event_id="event-test-0002"),
            )
        self.assertEqual(response.status_code, 202)
        event = WebsiteLeadEvent.objects.get(event_id="event-test-0002")
        self.assertIsNotNone(event.lead)
        self.assertIsNone(event.lead.phone)
        self.assertEqual(event.lead.email, "email@example.com")
        self.assertEqual(event.lead.source, Lead.Source.WEBSITE)
        self.assertEqual(event.phone, "")
        self.assertEqual(
            event.required_action, "Contact the lead and respond to the enquiry"
        )
        mocked_delay.assert_called_once()

    @patch("campaigns.tasks.send_website_event_alert.delay")
    def test_website_activity_does_not_overwrite_original_source(self, mocked_delay):
        lead = Lead.objects.create(
            name="Existing manual lead",
            phone="+919876543210",
            source=Lead.Source.MANUAL,
        )
        payload = {
            "schema_version": "1.0",
            "source": "example.com",
            "source_url": "https://example.com/contact",
            "contact": {"name": "Website name", "email": "", "phone": "9876543210"},
            "details": {"required_action": "Call before 5 PM"},
            "event_id": "event-test-0003",
            "event_type": "contact_enquiry",
            "reference_id": "contact-3",
            "occurred_at": "2026-09-04T10:00:00Z",
        }
        body = json.dumps(payload, separators=(",", ":")).encode()
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.generic(
                "POST",
                self.url,
                body,
                "application/json",
                **self.signed_headers(body, event_id="event-test-0003"),
            )
        self.assertEqual(response.status_code, 202)
        lead.refresh_from_db()
        event = WebsiteLeadEvent.objects.get(event_id="event-test-0003")
        self.assertEqual(lead.source, Lead.Source.MANUAL)
        self.assertEqual(event.lead, lead)
        self.assertEqual(event.required_action, "Call before 5 PM")

    def test_admin_can_complete_required_action(self):
        admin = User.objects.create_user(
            username="website-admin",
            email="website-admin@example.com",
            password="test-password",
            role="admin",
        )
        lead = Lead.objects.create(
            name="Action lead", phone="+919999999999", source=Lead.Source.WEBSITE
        )
        event = WebsiteLeadEvent.objects.create(
            event_id="event-action-0001",
            event_type=WebsiteLeadEvent.EventType.COURSE_ENQUIRY,
            lead=lead,
            name=lead.name,
            phone=lead.phone,
            payload={},
            payload_sha256="a" * 64,
            required_action="Call about the course",
        )
        self.client.force_authenticate(admin)
        response = self.client.patch(
            f"/api/website-events/{event.id}/action/",
            {"action_status": "completed"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        event.refresh_from_db()
        self.assertEqual(event.action_status, WebsiteLeadEvent.ActionStatus.COMPLETED)
        self.assertEqual(event.actioned_by, admin)
        self.assertIsNotNone(event.actioned_at)
        self.assertTrue(
            lead.activities.filter(
                action_type=Activity.ActionType.WEBSITE_ACTION_UPDATED
            ).exists()
        )

    def test_rejects_expired_timestamp(self):
        body = b'{"event_type":"contact_enquiry"}'
        headers = self.signed_headers(body, timestamp=int(time.time()) - 301)
        response = self.client.generic("POST", self.url, body, "application/json", **headers)
        self.assertEqual(response.status_code, 401)
