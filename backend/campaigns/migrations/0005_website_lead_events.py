from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("campaigns", "0004_media_templates_and_campaigns"),
        ("leads", "0004_lead_whatsapp_opt_in_fields"),
    ]

    operations = [
        migrations.CreateModel(
            name="WebsiteLeadEvent",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("event_id", models.CharField(max_length=128, unique=True)),
                ("event_type", models.CharField(choices=[("contact_enquiry", "Contact enquiry"), ("membership_enquiry", "Membership enquiry"), ("membership_registration", "Membership registration"), ("membership_payment_confirmed", "Membership payment confirmed"), ("course_enquiry", "Course enquiry"), ("course_registration", "Course registration"), ("course_payment_confirmed", "Course payment confirmed"), ("competition_sponsor_enquiry", "Competition sponsor enquiry"), ("competition_volunteer_registration", "Competition volunteer registration"), ("competition_registration", "Competition registration"), ("competition_payment_confirmed", "Competition payment confirmed"), ("store_question", "Store question"), ("store_enquiry", "Store enquiry"), ("store_purchase_confirmed", "Store purchase confirmed")], db_index=True, max_length=40)),
                ("name", models.CharField(blank=True, default="", max_length=255)),
                ("phone", models.CharField(blank=True, db_index=True, default="", max_length=15)),
                ("email", models.EmailField(blank=True, default="", max_length=254)),
                ("payload", models.JSONField()),
                ("payload_sha256", models.CharField(max_length=64)),
                ("received_at", models.DateTimeField(auto_now_add=True, db_index=True)),
                ("lead", models.ForeignKey(null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="website_events", to="leads.lead")),
            ],
            options={"ordering": ["-received_at"]},
        ),
        migrations.AlterField(
            model_name="messagelog",
            name="campaign",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name="message_logs", to="campaigns.campaign"),
        ),
        migrations.AlterField(
            model_name="messagelog",
            name="lead",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name="message_logs", to="leads.lead"),
        ),
        migrations.AddField(
            model_name="messagelog",
            name="website_event",
            field=models.OneToOneField(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name="notification", to="campaigns.websiteleadevent"),
        ),
    ]
