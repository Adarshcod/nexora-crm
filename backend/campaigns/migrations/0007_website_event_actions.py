from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


DEFAULT_ACTIONS = {
    "contact_enquiry": "Contact the lead and respond to the enquiry",
    "membership_enquiry": "Contact the lead about community membership",
    "membership_registration": "Review the membership registration and follow up",
    "membership_payment_confirmed": "Verify payment and complete membership onboarding",
    "course_enquiry": "Contact the lead about the requested course",
    "course_registration": "Review the course registration and follow up",
    "course_payment_confirmed": "Verify payment and complete course onboarding",
    "competition_sponsor_enquiry": "Review the sponsorship enquiry and respond",
    "competition_volunteer_registration": "Review the volunteer registration",
    "competition_registration": "Review the competition registration",
    "competition_payment_confirmed": "Verify the competition payment and registration",
    "store_question": "Respond to the store question",
    "store_enquiry": "Respond to the store enquiry",
    "store_purchase_confirmed": "Verify the order and begin fulfilment",
}


def backfill_website_leads_and_activity(apps, schema_editor):
    Lead = apps.get_model("leads", "Lead")
    Activity = apps.get_model("leads", "Activity")
    WebsiteLeadEvent = apps.get_model("campaigns", "WebsiteLeadEvent")

    for event in WebsiteLeadEvent.objects.order_by("received_at", "id").iterator():
        payload = event.payload if isinstance(event.payload, dict) else {}
        contact = payload.get("contact") if isinstance(payload.get("contact"), dict) else {}
        details = payload.get("details") if isinstance(payload.get("details"), dict) else {}
        supplied_action = (
            details.get("required_action")
            or details.get("action_required")
            or details.get("next_action")
        )
        if isinstance(supplied_action, (dict, list)):
            supplied_action = ""
        event.required_action = (
            str(supplied_action).strip()[:255]
            if supplied_action
            else DEFAULT_ACTIONS.get(event.event_type, "Review this website activity and follow up")
        )

        lead = event.lead
        if lead is None:
            phone = event.phone or contact.get("phone") or None
            email = str(event.email or contact.get("email") or "").strip()
            if phone:
                lead = Lead.objects.filter(phone=phone).first()
            if lead is None and email:
                email_matches = Lead.objects.filter(email__iexact=email)
                if phone:
                    email_matches = email_matches.filter(phone__isnull=True)
                lead = email_matches.order_by("-created_at").first()
            if lead is None:
                lead = Lead.objects.create(
                    name=event.name or contact.get("name") or email or "Website lead",
                    phone=phone,
                    email=email,
                    city=str(contact.get("city") or "")[:255],
                    course=str(details.get("course") or details.get("course_name") or "")[:255],
                    source="website",
                )
            elif phone and not lead.phone:
                lead.phone = phone
                lead.save(update_fields=["phone", "updated_at"])
            event.lead = lead

        event.save(update_fields=["lead", "required_action"])
        if not Activity.objects.filter(
            lead_id=lead.id,
            action_type="website_activity",
            metadata__event_id=event.event_id,
        ).exists():
            Activity.objects.create(
                lead_id=lead.id,
                user=None,
                action_type="website_activity",
                description=f"Website activity: {event.event_type.replace('_', ' ').title()}",
                metadata={
                    "event_id": event.event_id,
                    "event_type": event.event_type,
                    "source_url": payload.get("source_url", ""),
                    "reference_id": payload.get("reference_id", ""),
                    "required_action": event.required_action,
                },
            )


class Migration(migrations.Migration):
    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("leads", "0005_nullable_phone_and_website_activity"),
        ("campaigns", "0006_whatsappintegration_website_alerts_enabled"),
    ]

    operations = [
        migrations.AddField(
            model_name="websiteleadevent",
            name="required_action",
            field=models.CharField(blank=True, default="", max_length=255),
        ),
        migrations.AddField(
            model_name="websiteleadevent",
            name="action_status",
            field=models.CharField(
                choices=[
                    ("pending", "Pending"),
                    ("in_progress", "In progress"),
                    ("completed", "Completed"),
                    ("dismissed", "Dismissed"),
                ],
                db_index=True,
                default="pending",
                max_length=20,
            ),
        ),
        migrations.AddField(
            model_name="websiteleadevent",
            name="actioned_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="websiteleadevent",
            name="actioned_by",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="website_actions",
                to=settings.AUTH_USER_MODEL,
            ),
        ),
        migrations.RunPython(backfill_website_leads_and_activity, migrations.RunPython.noop),
    ]
