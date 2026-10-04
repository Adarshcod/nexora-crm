from types import SimpleNamespace

from django.test import SimpleTestCase, override_settings

from campaigns.tasks import build_website_alert_parameters, build_website_event_summary


@override_settings(WEBSITE_EVENTS_ADMIN_URL="https://crm.example.com/campaigns")
class WebsiteEventSummaryTests(SimpleTestCase):
    def test_course_payment_contains_all_safe_details(self):
        summary = build_website_event_summary(
            {
                "reference_id": "course-payment-42",
                "details": {
                    "course": "Advanced Robotics",
                    "amount": 4999,
                    "payment_id": "pay_123",
                    "batch": ["Weekend", "Morning"],
                    "access_token": "must-not-appear",
                },
            }
        )
        self.assertIn("Course: Advanced Robotics", summary)
        self.assertIn("Amount: 4999", summary)
        self.assertIn("Payment Id: pay_123", summary)
        self.assertIn("Batch: Weekend, Morning", summary)
        self.assertIn("Reference: course-payment-42", summary)
        self.assertIn("CRM: https://crm.example.com/campaigns", summary)
        self.assertNotIn("must-not-appear", summary)

    def test_store_purchase_summary_is_deterministic_and_capped(self):
        payload = {
            "reference_id": "order-7",
            "details": {
                "product": {"name": "Robot Kit", "sku": "RK-1"},
                "payment_id": "pay_store_7",
                "quantity": 2,
            },
        }
        first = build_website_event_summary(payload, max_length=120)
        second = build_website_event_summary(payload, max_length=120)
        self.assertEqual(first, second)
        self.assertLessEqual(len(first), 120)
        self.assertIn("Product Name: Robot Kit", first)
        self.assertIn("Payment Id: pay_store_7", first)

    def test_alert_parameters_follow_template_body_and_clean_free_text(self):
        event = SimpleNamespace(
            event_id="event-volunteer-1",
            name="Prince Jha",
            email="prince@example.com",
            phone="+9181287190253",
            payload={"reference_id": "volunteer-7"},
            get_event_type_display=lambda: "Competition volunteer registration",
        )
        four = SimpleNamespace(
            body_text="Activity {{1}}\nName {{2}}\nPhone {{3}}\nDetails {{4}}"
        )
        parameters = build_website_alert_parameters(
            four,
            event,
            "Available Friday\n10 AM\tto 4 PM",
        )
        self.assertEqual(len(parameters), 4)
        self.assertEqual(parameters[3], "Available Friday 10 AM to 4 PM")

        six = SimpleNamespace(body_text="{{1}} {{2}} {{3}} {{4}} {{5}} {{6}}")
        self.assertEqual(
            len(build_website_alert_parameters(six, event, "Details")),
            6,
        )
