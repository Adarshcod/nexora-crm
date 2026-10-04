from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion
import django.utils.timezone


class Migration(migrations.Migration):
    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("campaigns", "0002_alter_messagelog_wa_message_id"),
    ]

    operations = [
        migrations.AddField(
            model_name="watemplate",
            name="meta_template_id",
            field=models.CharField(blank=True, db_index=True, default="", max_length=255),
        ),
        migrations.AddField(
            model_name="watemplate",
            name="category",
            field=models.CharField(choices=[("MARKETING", "Marketing"), ("UTILITY", "Utility"), ("AUTHENTICATION", "Authentication")], default="MARKETING", max_length=20),
        ),
        migrations.AddField(
            model_name="watemplate",
            name="language",
            field=models.CharField(default="en_US", max_length=20),
        ),
        migrations.AddField(
            model_name="watemplate",
            name="status",
            field=models.CharField(choices=[("LOCAL", "Local"), ("PENDING", "Pending approval"), ("APPROVED", "Approved"), ("REJECTED", "Rejected"), ("PAUSED", "Paused"), ("DISABLED", "Disabled")], default="LOCAL", max_length=20),
        ),
        migrations.AddField(model_name="watemplate", name="footer_text", field=models.CharField(blank=True, default="", max_length=60)),
        migrations.AddField(model_name="watemplate", name="variable_examples", field=models.JSONField(blank=True, default=list)),
        migrations.AddField(model_name="watemplate", name="rejection_reason", field=models.TextField(blank=True, default="")),
        migrations.AddField(model_name="watemplate", name="updated_at", field=models.DateTimeField(auto_now=True)),
        migrations.AddField(model_name="watemplate", name="synced_at", field=models.DateTimeField(blank=True, null=True)),
        migrations.AddField(model_name="campaign", name="audience_filters", field=models.JSONField(blank=True, default=dict)),
        migrations.AddField(model_name="messagelog", name="provider_error_code", field=models.CharField(blank=True, default="", max_length=100)),
        migrations.AddField(model_name="messagelog", name="attempts", field=models.PositiveSmallIntegerField(default=0)),
        migrations.AddField(model_name="messagelog", name="recipient_phone", field=models.CharField(blank=True, default="", max_length=20)),
        migrations.AddField(model_name="messagelog", name="request_payload", field=models.JSONField(blank=True, default=dict)),
        migrations.AddField(model_name="messagelog", name="provider_response", field=models.JSONField(blank=True, default=dict)),
        migrations.AddField(
            model_name="messagelog",
            name="created_at",
            field=models.DateTimeField(auto_now_add=True, db_index=True, default=django.utils.timezone.now),
            preserve_default=False,
        ),
        migrations.AddField(model_name="messagelog", name="last_attempt_at", field=models.DateTimeField(blank=True, null=True)),
        migrations.AddIndex(model_name="messagelog", index=models.Index(fields=["status", "created_at"], name="campaign_msg_status_time_idx")),
        migrations.CreateModel(
            name="WhatsAppIntegration",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("is_enabled", models.BooleanField(default=False)),
                ("daily_limit", models.PositiveIntegerField(default=1000)),
                ("messages_per_second", models.PositiveSmallIntegerField(default=10)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("updated_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="whatsapp_integration_updates", to=settings.AUTH_USER_MODEL)),
            ],
            options={"verbose_name": "WhatsApp integration"},
        ),
        migrations.CreateModel(
            name="WhatsAppWebhookEvent",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("event_key", models.CharField(max_length=64, unique=True)),
                ("event_type", models.CharField(blank=True, default="", max_length=40)),
                ("payload", models.JSONField(default=dict)),
                ("processed", models.BooleanField(default=False)),
                ("error", models.TextField(blank=True, default="")),
                ("received_at", models.DateTimeField(auto_now_add=True, db_index=True)),
                ("processed_at", models.DateTimeField(blank=True, null=True)),
            ],
            options={"ordering": ["-received_at"]},
        ),
        migrations.CreateModel(
            name="WhatsAppInboundMessage",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("wa_message_id", models.CharField(max_length=255, unique=True)),
                ("phone", models.CharField(db_index=True, max_length=20)),
                ("contact_name", models.CharField(blank=True, default="", max_length=255)),
                ("message_type", models.CharField(blank=True, default="", max_length=40)),
                ("text", models.TextField(blank=True, default="")),
                ("raw_payload", models.JSONField(default=dict)),
                ("received_at", models.DateTimeField(db_index=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
            options={"ordering": ["-received_at"]},
        ),
    ]
