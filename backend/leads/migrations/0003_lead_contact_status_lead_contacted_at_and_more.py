from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        (
            "leads",
            "0002_activity_customfield_customfieldvalue_note_reminder_and_more",
        ),
    ]

    operations = [
        migrations.AddField(
            model_name="lead",
            name="contact_status",
            field=models.CharField(
                choices=[
                    ("not_contacted", "Not Contacted"),
                    ("attempted", "Attempted"),
                    ("contacted", "Contacted"),
                ],
                default="not_contacted",
                max_length=20,
            ),
        ),
        migrations.AddField(
            model_name="lead",
            name="contacted_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddIndex(
            model_name="lead",
            index=models.Index(
                fields=["contact_status"], name="leads_lead_contact_idx"
            ),
        ),
    ]
