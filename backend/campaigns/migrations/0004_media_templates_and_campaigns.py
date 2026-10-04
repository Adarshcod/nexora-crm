from django.db import migrations, models

import campaigns.models


class Migration(migrations.Migration):
    dependencies = [("campaigns", "0003_whatsapp_integration_upgrade")]

    operations = [
        migrations.AddField(
            model_name="watemplate",
            name="header_type",
            field=models.CharField(
                choices=[("NONE", "No media"), ("IMAGE", "Image"), ("VIDEO", "Video"), ("DOCUMENT", "Document")],
                default="NONE",
                max_length=10,
            ),
        ),
        migrations.AddField(
            model_name="campaign",
            name="media_file",
            field=models.FileField(blank=True, max_length=255, storage=campaigns.models.private_media_storage, upload_to=campaigns.models.campaign_media_path),
        ),
        migrations.AddField(model_name="campaign", name="media_type", field=models.CharField(blank=True, default="", max_length=10)),
        migrations.AddField(model_name="campaign", name="media_original_name", field=models.CharField(blank=True, default="", max_length=255)),
        migrations.AddField(model_name="campaign", name="meta_media_id", field=models.CharField(blank=True, default="", max_length=255)),
        migrations.AlterField(
            model_name="campaign",
            name="status",
            field=models.CharField(choices=[("draft", "Draft"), ("preparing", "Preparing media"), ("running", "Running"), ("done", "Done"), ("failed", "Failed")], default="draft", max_length=20),
        ),
    ]
