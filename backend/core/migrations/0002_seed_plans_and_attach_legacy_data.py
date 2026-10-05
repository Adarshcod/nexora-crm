from decimal import Decimal

from django.db import migrations


def seed_and_attach(apps, schema_editor):
    Plan = apps.get_model("core", "Plan")
    Organization = apps.get_model("core", "Organization")
    Subscription = apps.get_model("core", "Subscription")
    User = apps.get_model("accounts", "User")
    Lead = apps.get_model("leads", "Lead")
    DataImport = apps.get_model("leads", "DataImport")
    CustomField = apps.get_model("leads", "CustomField")

    plan_specs = [
        {
            "slug": "starter",
            "name": "Starter",
            "monthly_price": Decimal("49.00"),
            "max_users": 5,
            "max_leads": 5000,
            "monthly_messages": 2500,
            "storage_mb": 2048,
            "sort_order": 10,
            "features": ["Lead management", "Website capture", "WhatsApp campaigns"],
        },
        {
            "slug": "growth",
            "name": "Growth",
            "monthly_price": Decimal("129.00"),
            "max_users": 20,
            "max_leads": 50000,
            "monthly_messages": 15000,
            "storage_mb": 10240,
            "sort_order": 20,
            "features": ["Automations", "Audit logs", "Integrations", "White label"],
        },
        {
            "slug": "scale",
            "name": "Scale",
            "monthly_price": Decimal("299.00"),
            "max_users": 100,
            "max_leads": 500000,
            "monthly_messages": 100000,
            "storage_mb": 51200,
            "sort_order": 30,
            "features": ["Priority support", "Advanced limits", "Automated backups"],
        },
    ]
    plans = {}
    for spec in plan_specs:
        slug = spec.pop("slug")
        plan, _ = Plan.objects.update_or_create(slug=slug, defaults=spec)
        plans[slug] = plan

    has_legacy_data = (
        User.objects.filter(organization__isnull=True).exists()
        or Lead.objects.filter(organization__isnull=True).exists()
    )
    if not has_legacy_data:
        return

    organization, _ = Organization.objects.get_or_create(
        slug="legacy-workspace",
        defaults={
            "name": "Legacy workspace",
            "brand_name": "Nexora CRM",
            "status": "active",
            "plan": plans["scale"],
            "onboarding_completed": True,
        },
    )
    Subscription.objects.get_or_create(
        organization=organization, defaults={"status": "self_hosted"}
    )
    User.objects.filter(organization__isnull=True).update(organization=organization)
    Lead.objects.filter(organization__isnull=True).update(organization=organization)
    DataImport.objects.filter(organization__isnull=True).update(organization=organization)
    CustomField.objects.filter(organization__isnull=True).update(organization=organization)

    for model_name in (
        "Campaign",
        "MessageLog",
        "WAAutomationRule",
        "WAAutomationRun",
        "WATemplate",
        "WebsiteLeadEvent",
        "WhatsAppInboundMessage",
        "WhatsAppIntegration",
        "WhatsAppWebhookEvent",
    ):
        model = apps.get_model("campaigns", model_name)
        model.objects.filter(organization__isnull=True).update(organization=organization)


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0001_initial"),
        ("accounts", "0003_user_organization"),
        ("leads", "0006_customfield_organization_dataimport_organization_and_more"),
        ("campaigns", "0009_campaign_organization_messagelog_organization_and_more"),
    ]

    operations = [migrations.RunPython(seed_and_attach, migrations.RunPython.noop)]
