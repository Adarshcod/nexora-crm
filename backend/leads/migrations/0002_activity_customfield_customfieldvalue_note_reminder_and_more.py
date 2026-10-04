"""Matches the migration name already applied by the production deployment."""

from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("leads", "0001_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="CustomField",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("label", models.CharField(max_length=255)),
                ("field_type", models.CharField(choices=[("text", "Text"), ("textarea", "Text Area"), ("dropdown", "Dropdown"), ("checkbox", "Checkbox"), ("radio", "Radio"), ("number", "Number"), ("date", "Date"), ("email", "Email")], max_length=20)),
                ("placeholder", models.CharField(blank=True, default="", max_length=255)),
                ("required", models.BooleanField(default=False)),
                ("options", models.JSONField(blank=True, default=list, help_text="Options for dropdown/radio/checkbox")),
                ("default_value", models.CharField(blank=True, default="", max_length=255)),
                ("order", models.PositiveIntegerField(default=0)),
                ("is_active", models.BooleanField(default=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("created_by", models.ForeignKey(null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="custom_fields_created", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ["order", "id"]},
        ),
        migrations.CreateModel(
            name="Note",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("text", models.TextField()),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("created_by", models.ForeignKey(null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="notes_created", to=settings.AUTH_USER_MODEL)),
                ("lead", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="lead_notes", to="leads.lead")),
            ],
            options={"ordering": ["-created_at"]},
        ),
        migrations.CreateModel(
            name="Reminder",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("note", models.TextField()),
                ("reminder_at", models.DateTimeField(db_index=True)),
                ("status", models.CharField(choices=[("pending", "Pending"), ("completed", "Completed"), ("dismissed", "Dismissed"), ("overdue", "Overdue")], default="pending", max_length=20)),
                ("notified", models.BooleanField(default=False)),
                ("completed_at", models.DateTimeField(blank=True, null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("assigned_to", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="reminders", to=settings.AUTH_USER_MODEL)),
                ("created_by", models.ForeignKey(null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="reminders_created", to=settings.AUTH_USER_MODEL)),
                ("lead", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="reminders", to="leads.lead")),
            ],
            options={"ordering": ["reminder_at"]},
        ),
        migrations.CreateModel(
            name="Activity",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("action_type", models.CharField(choices=[("lead_created", "Lead Created"), ("lead_updated", "Lead Updated"), ("status_changed", "Status Changed"), ("note_added", "Note Added"), ("reminder_created", "Reminder Created"), ("reminder_completed", "Reminder Completed"), ("assigned", "Lead Assigned"), ("campaign_sent", "Campaign Sent"), ("imported", "Lead Imported")], max_length=30)),
                ("description", models.TextField()),
                ("metadata", models.JSONField(blank=True, default=dict)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("lead", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="activities", to="leads.lead")),
                ("user", models.ForeignKey(null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="activities", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ["-created_at"], "verbose_name_plural": "activities"},
        ),
        migrations.CreateModel(
            name="CustomFieldValue",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("value", models.TextField(blank=True, default="")),
                ("field", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="values", to="leads.customfield")),
                ("lead", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="custom_values", to="leads.lead")),
            ],
            options={"ordering": ["field__order"], "unique_together": {("lead", "field")}},
        ),
        migrations.AddIndex(model_name="lead", index=models.Index(fields=["status"], name="leads_lead_status_idx")),
        migrations.AddIndex(model_name="lead", index=models.Index(fields=["assigned_to"], name="leads_lead_assigned_idx")),
        migrations.AddIndex(model_name="lead", index=models.Index(fields=["phone"], name="leads_lead_phone_idx")),
        migrations.AddIndex(model_name="reminder", index=models.Index(fields=["status", "reminder_at"], name="leads_rem_status_time_idx")),
        migrations.AddIndex(model_name="reminder", index=models.Index(fields=["assigned_to", "status"], name="leads_rem_assigned_idx")),
        migrations.AddIndex(model_name="activity", index=models.Index(fields=["lead", "-created_at"], name="leads_act_lead_time_idx")),
    ]
