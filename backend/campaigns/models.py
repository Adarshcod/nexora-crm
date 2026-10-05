import uuid
from pathlib import Path

from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.db import models

from leads.models import Lead


private_media_storage = FileSystemStorage(location=settings.PRIVATE_MEDIA_ROOT)


def campaign_media_path(instance, filename):
    extension = Path(filename).suffix.lower()
    return f"campaigns/{uuid.uuid4().hex}{extension}"


class WATemplate(models.Model):
    class HeaderType(models.TextChoices):
        NONE = "NONE", "No media"
        IMAGE = "IMAGE", "Image"
        VIDEO = "VIDEO", "Video"
        DOCUMENT = "DOCUMENT", "Document"

    class Category(models.TextChoices):
        MARKETING = "MARKETING", "Marketing"
        UTILITY = "UTILITY", "Utility"
        AUTHENTICATION = "AUTHENTICATION", "Authentication"

    class Status(models.TextChoices):
        LOCAL = "LOCAL", "Local"
        PENDING = "PENDING", "Pending approval"
        APPROVED = "APPROVED", "Approved"
        REJECTED = "REJECTED", "Rejected"
        PAUSED = "PAUSED", "Paused"
        DISABLED = "DISABLED", "Disabled"

    organization = models.ForeignKey("core.Organization", on_delete=models.CASCADE, related_name="wa_templates")
    name = models.CharField(max_length=255)
    display_name = models.CharField(max_length=255)
    meta_template_id = models.CharField(max_length=255, blank=True, default="", db_index=True)
    category = models.CharField(
        max_length=20, choices=Category.choices, default=Category.MARKETING
    )
    language = models.CharField(max_length=20, default="en_US")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.LOCAL)
    body_text = models.TextField()
    header_type = models.CharField(
        max_length=10, choices=HeaderType.choices, default=HeaderType.NONE
    )
    footer_text = models.CharField(max_length=60, blank=True, default="")
    variables = models.JSONField(default=list, blank=True)
    variable_examples = models.JSONField(default=list, blank=True)
    rejection_reason = models.TextField(blank=True, default="")
    is_active = models.BooleanField(default=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="wa_templates",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    synced_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "name"], name="wa_template_org_name_unique"
            )
        ]

    def __str__(self):
        return self.display_name


class Campaign(models.Model):
    class CampaignType(models.TextChoices):
        ADMISSION = "admission", "Admission"
        DEMO = "demo", "Demo"
        FEEDBACK = "feedback", "Feedback"
        CUSTOM = "custom", "Custom"

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        PREPARING = "preparing", "Preparing media"
        RUNNING = "running", "Running"
        DONE = "done", "Done"
        FAILED = "failed", "Failed"

    organization = models.ForeignKey(
        "core.Organization", on_delete=models.CASCADE, related_name="campaigns"
    )
    name = models.CharField(max_length=255)
    campaign_type = models.CharField(
        max_length=20, choices=CampaignType.choices, default=CampaignType.CUSTOM
    )
    template = models.ForeignKey(
        WATemplate, on_delete=models.PROTECT, related_name="campaigns"
    )
    leads = models.ManyToManyField(Lead, blank=True, related_name="campaigns")
    audience_filters = models.JSONField(default=dict, blank=True)
    media_file = models.FileField(
        upload_to=campaign_media_path,
        storage=private_media_storage,
        blank=True,
        max_length=255,
    )
    media_type = models.CharField(max_length=10, blank=True, default="")
    media_original_name = models.CharField(max_length=255, blank=True, default="")
    meta_media_id = models.CharField(max_length=255, blank=True, default="")
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.DRAFT
    )
    scheduled_at = models.DateTimeField(null=True, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="campaigns",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "name"], name="campaign_org_name_unique"
            )
        ]

    def __str__(self):
        return f"{self.name} ({self.status})"


class MessageLog(models.Model):
    class Status(models.TextChoices):
        QUEUED = "queued", "Queued"
        SENT = "sent", "Sent"
        DELIVERED = "delivered", "Delivered"
        READ = "read", "Read"
        FAILED = "failed", "Failed"

    organization = models.ForeignKey("core.Organization", on_delete=models.CASCADE, related_name="message_logs")
    campaign = models.ForeignKey(
        Campaign, on_delete=models.CASCADE, related_name="message_logs", null=True, blank=True
    )
    lead = models.ForeignKey(
        Lead, on_delete=models.CASCADE, related_name="message_logs", null=True, blank=True
    )
    website_event = models.OneToOneField(
        "WebsiteLeadEvent",
        on_delete=models.CASCADE,
        related_name="notification",
        null=True,
        blank=True,
    )
    wa_message_id = models.CharField(max_length=255, blank=True, default="", db_index=True)
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.QUEUED
    )
    error_reason = models.TextField(blank=True, default="")
    provider_error_code = models.CharField(max_length=100, blank=True, default="")
    attempts = models.PositiveSmallIntegerField(default=0)
    recipient_phone = models.CharField(max_length=20, blank=True, default="")
    request_payload = models.JSONField(default=dict, blank=True)
    provider_response = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    last_attempt_at = models.DateTimeField(null=True, blank=True)
    sent_at = models.DateTimeField(null=True, blank=True)
    delivered_at = models.DateTimeField(null=True, blank=True)
    read_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-sent_at"]
        unique_together = [("campaign", "lead")]
        indexes = [
            models.Index(fields=["status", "created_at"], name="campaign_msg_status_time_idx"),
        ]

    def __str__(self):
        recipient = self.recipient_phone or (self.lead.phone if self.lead else "unknown")
        return f"{recipient} — {self.status}"


class WhatsAppIntegration(models.Model):
    organization = models.OneToOneField("core.Organization", on_delete=models.CASCADE, related_name="whatsapp_integration")
    encrypted_credentials = models.TextField(blank=True, default="")
    graph_api_version = models.CharField(max_length=20, default="v26.0")
    is_enabled = models.BooleanField(default=False)
    website_alerts_enabled = models.BooleanField(default=True)
    website_alert_phone = models.CharField(max_length=20, blank=True, default="")
    website_alert_template = models.CharField(max_length=255, blank=True, default="")
    daily_limit = models.PositiveIntegerField(default=1000)
    messages_per_second = models.PositiveSmallIntegerField(default=10)
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="whatsapp_integration_updates",
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "WhatsApp integration"

    def save(self, *args, **kwargs):
        self.daily_limit = min(max(int(self.daily_limit), 1), 1000)
        self.messages_per_second = min(max(int(self.messages_per_second), 1), 20)
        super().save(*args, **kwargs)

    @classmethod
    def load(cls, organization):
        instance, _ = cls.objects.get_or_create(organization=organization)
        return instance


class WAAutomationRule(models.Model):
    class Trigger(models.TextChoices):
        LEAD_CREATED = "lead_created", "Lead created"
        LEAD_STATUS_CHANGED = "lead_status_changed", "Lead status changed"
        WEBSITE_LEAD_CAPTURED = "website_lead_captured", "Website lead captured"

    organization = models.ForeignKey("core.Organization", on_delete=models.CASCADE, related_name="wa_automation_rules")
    name = models.CharField(max_length=255)
    trigger = models.CharField(max_length=40, choices=Trigger.choices, db_index=True)
    template = models.ForeignKey(
        WATemplate, on_delete=models.PROTECT, related_name="automation_rules"
    )
    trigger_status = models.CharField(
        max_length=20, choices=Lead.Status.choices, blank=True, default=""
    )
    lead_source = models.CharField(
        max_length=20, choices=Lead.Source.choices, blank=True, default=""
    )
    delay_minutes = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True, db_index=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="wa_automation_rules",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "name"], name="wa_rule_org_name_unique"
            )
        ]
        indexes = [
            models.Index(
                fields=["trigger", "is_active"],
                name="wa_rule_trigger_active_idx",
            ),
        ]

    def __str__(self):
        return self.name


class WAAutomationRun(models.Model):
    class Status(models.TextChoices):
        QUEUED = "queued", "Queued"
        PROCESSING = "processing", "Processing"
        SENT = "sent", "Sent"
        SKIPPED = "skipped", "Skipped"
        FAILED = "failed", "Failed"

    organization = models.ForeignKey("core.Organization", on_delete=models.CASCADE, related_name="wa_automation_runs")
    rule = models.ForeignKey(
        WAAutomationRule, on_delete=models.CASCADE, related_name="runs"
    )
    lead = models.ForeignKey(
        Lead, on_delete=models.CASCADE, related_name="wa_automation_runs"
    )
    message_log = models.OneToOneField(
        MessageLog,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="automation_run",
    )
    event_key = models.CharField(max_length=255)
    trigger_context = models.JSONField(default=dict, blank=True)
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.QUEUED, db_index=True
    )
    scheduled_for = models.DateTimeField(db_index=True)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    error_reason = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["rule", "event_key"], name="wa_rule_event_unique"
            )
        ]
        indexes = [
            models.Index(
                fields=["status", "scheduled_for"],
                name="wa_run_status_due_idx",
            ),
        ]

    def __str__(self):
        return f"{self.rule.name}: {self.lead} ({self.status})"


class WhatsAppWebhookEvent(models.Model):
    organization = models.ForeignKey("core.Organization", on_delete=models.CASCADE, related_name="whatsapp_webhook_events")
    event_key = models.CharField(max_length=64)
    event_type = models.CharField(max_length=40, blank=True, default="")
    payload = models.JSONField(default=dict)
    processed = models.BooleanField(default=False)
    error = models.TextField(blank=True, default="")
    received_at = models.DateTimeField(auto_now_add=True, db_index=True)
    processed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-received_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "event_key"], name="wa_webhook_org_event_unique"
            )
        ]


class WhatsAppInboundMessage(models.Model):
    organization = models.ForeignKey("core.Organization", on_delete=models.CASCADE, related_name="whatsapp_inbound_messages")
    wa_message_id = models.CharField(max_length=255)
    phone = models.CharField(max_length=20, db_index=True)
    contact_name = models.CharField(max_length=255, blank=True, default="")
    message_type = models.CharField(max_length=40, blank=True, default="")
    text = models.TextField(blank=True, default="")
    raw_payload = models.JSONField(default=dict)
    received_at = models.DateTimeField(db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-received_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "wa_message_id"], name="wa_inbound_org_message_unique"
            )
        ]


class WebsiteLeadEvent(models.Model):
    class EventType(models.TextChoices):
        CONTACT_ENQUIRY = "contact_enquiry", "Contact enquiry"
        MEMBERSHIP_ENQUIRY = "membership_enquiry", "Membership enquiry"
        MEMBERSHIP_REGISTRATION = "membership_registration", "Membership registration"
        MEMBERSHIP_PAYMENT_CONFIRMED = "membership_payment_confirmed", "Membership payment confirmed"
        COURSE_ENQUIRY = "course_enquiry", "Course enquiry"
        COURSE_REGISTRATION = "course_registration", "Course registration"
        COURSE_PAYMENT_CONFIRMED = "course_payment_confirmed", "Course payment confirmed"
        COMPETITION_SPONSOR_ENQUIRY = "competition_sponsor_enquiry", "Competition sponsor enquiry"
        COMPETITION_VOLUNTEER_REGISTRATION = "competition_volunteer_registration", "Competition volunteer registration"
        COMPETITION_REGISTRATION = "competition_registration", "Competition registration"
        COMPETITION_PAYMENT_CONFIRMED = "competition_payment_confirmed", "Competition payment confirmed"
        STORE_QUESTION = "store_question", "Store question"
        STORE_ENQUIRY = "store_enquiry", "Store enquiry"
        STORE_PURCHASE_CONFIRMED = "store_purchase_confirmed", "Store purchase confirmed"

    class ActionStatus(models.TextChoices):
        PENDING = "pending", "Pending"
        IN_PROGRESS = "in_progress", "In progress"
        COMPLETED = "completed", "Completed"
        DISMISSED = "dismissed", "Dismissed"

    organization = models.ForeignKey("core.Organization", on_delete=models.CASCADE, related_name="website_lead_events")
    event_id = models.CharField(max_length=128)
    event_type = models.CharField(max_length=40, choices=EventType.choices, db_index=True)
    lead = models.ForeignKey(
        Lead, on_delete=models.SET_NULL, null=True, related_name="website_events"
    )
    name = models.CharField(max_length=255, blank=True, default="")
    phone = models.CharField(max_length=15, blank=True, default="", db_index=True)
    email = models.EmailField(blank=True, default="")
    payload = models.JSONField()
    payload_sha256 = models.CharField(max_length=64)
    required_action = models.CharField(max_length=255, blank=True, default="")
    action_status = models.CharField(
        max_length=20,
        choices=ActionStatus.choices,
        default=ActionStatus.PENDING,
        db_index=True,
    )
    actioned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="website_actions",
    )
    actioned_at = models.DateTimeField(null=True, blank=True)
    received_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-received_at"]
        constraints = [models.UniqueConstraint(fields=["organization", "event_id"], name="website_event_org_id_unique")]

    def __str__(self):
        return f"{self.event_type}: {self.phone}"
