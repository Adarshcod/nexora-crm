from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("campaigns", "0005_website_lead_events")]

    operations = [
        migrations.AddField(
            model_name="whatsappintegration",
            name="website_alerts_enabled",
            field=models.BooleanField(default=True),
        ),
    ]
