from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("leads", "0004_lead_whatsapp_opt_in_fields"),
    ]

    operations = [
        migrations.AlterField(
            model_name="lead",
            name="phone",
            field=models.CharField(blank=True, max_length=15, null=True, unique=True),
        ),
        migrations.AlterField(
            model_name="activity",
            name="action_type",
            field=models.CharField(
                choices=[
                    ("lead_created", "Lead Created"),
                    ("lead_updated", "Lead Updated"),
                    ("status_changed", "Status Changed"),
                    ("note_added", "Note Added"),
                    ("reminder_created", "Reminder Created"),
                    ("reminder_completed", "Reminder Completed"),
                    ("assigned", "Lead Assigned"),
                    ("campaign_sent", "Campaign Sent"),
                    ("imported", "Lead Imported"),
                    ("website_activity", "Website Activity"),
                    ("website_action_updated", "Website Action Updated"),
                ],
                max_length=30,
            ),
        ),
    ]
