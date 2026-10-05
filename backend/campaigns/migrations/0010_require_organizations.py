from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("campaigns", "0009_campaign_organization_messagelog_organization_and_more"),
        ("core", "0002_seed_plans_and_attach_legacy_data"),
    ]
    operations = [
        migrations.AlterField(model_name="campaign", name="organization", field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="campaigns", to="core.organization")),
        migrations.AlterField(model_name="messagelog", name="organization", field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="message_logs", to="core.organization")),
        migrations.AlterField(model_name="waautomationrule", name="organization", field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="wa_automation_rules", to="core.organization")),
        migrations.AlterField(model_name="waautomationrun", name="organization", field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="wa_automation_runs", to="core.organization")),
        migrations.AlterField(model_name="watemplate", name="organization", field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="wa_templates", to="core.organization")),
        migrations.AlterField(model_name="websiteleadevent", name="organization", field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="website_lead_events", to="core.organization")),
        migrations.AlterField(model_name="whatsappinboundmessage", name="organization", field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="whatsapp_inbound_messages", to="core.organization")),
        migrations.AlterField(model_name="whatsappintegration", name="organization", field=models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name="whatsapp_integration", to="core.organization")),
        migrations.AlterField(model_name="whatsappwebhookevent", name="organization", field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="whatsapp_webhook_events", to="core.organization")),
    ]
