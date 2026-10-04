from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("leads", "0003_lead_contact_status_lead_contacted_at_and_more"),
    ]

    operations = [
        migrations.AddField(
            model_name="lead",
            name="whatsapp_opt_in",
            field=models.BooleanField(db_index=True, default=False),
        ),
        migrations.AddField(
            model_name="lead",
            name="whatsapp_opted_in_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="lead",
            name="whatsapp_opt_in_source",
            field=models.CharField(blank=True, default="", max_length=100),
        ),
    ]
