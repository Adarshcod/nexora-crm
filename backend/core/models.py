import uuid

from django.conf import settings
from django.db import models
from django.utils import timezone


class Plan(models.Model):
    slug = models.SlugField(unique=True)
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True, default="")
    monthly_price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    currency = models.CharField(max_length=3, default="USD")
    stripe_price_id = models.CharField(max_length=255, blank=True, default="")
    max_users = models.PositiveIntegerField(default=3)
    max_leads = models.PositiveIntegerField(default=1000)
    monthly_messages = models.PositiveIntegerField(default=1000)
    storage_mb = models.PositiveIntegerField(default=1024)
    features = models.JSONField(default=list, blank=True)
    is_active = models.BooleanField(default=True)
    is_public = models.BooleanField(default=True)
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["sort_order", "monthly_price"]

    def __str__(self):
        return self.name


class Organization(models.Model):
    class Status(models.TextChoices):
        TRIAL = "trial", "Trial"
        ACTIVE = "active", "Active"
        PAST_DUE = "past_due", "Past due"
        SUSPENDED = "suspended", "Suspended"
        CANCELLATION_PENDING = "cancellation_pending", "Cancellation pending"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255)
    slug = models.SlugField(max_length=80, unique=True)
    status = models.CharField(max_length=30, choices=Status.choices, default=Status.TRIAL)
    plan = models.ForeignKey(Plan, on_delete=models.PROTECT, related_name="organizations")
    trial_ends_at = models.DateTimeField(null=True, blank=True)
    onboarding_completed = models.BooleanField(default=False)
    legal_name = models.CharField(max_length=255, blank=True, default="")
    support_email = models.EmailField(blank=True, default="")
    brand_name = models.CharField(max_length=100, default="Nexora CRM")
    primary_color = models.CharField(max_length=7, default="#5b5ee8")
    logo_url = models.URLField(blank=True, default="")
    custom_domain = models.CharField(max_length=255, blank=True, default="")
    stripe_customer_id = models.CharField(max_length=255, blank=True, default="", db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name


class Subscription(models.Model):
    organization = models.OneToOneField(
        Organization, on_delete=models.CASCADE, related_name="subscription"
    )
    stripe_subscription_id = models.CharField(max_length=255, blank=True, default="", db_index=True)
    status = models.CharField(max_length=40, default="trialing")
    current_period_end = models.DateTimeField(null=True, blank=True)
    cancel_at_period_end = models.BooleanField(default=False)
    updated_at = models.DateTimeField(auto_now=True)


class LegalAcceptance(models.Model):
    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name="legal_acceptances")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="legal_acceptances")
    document = models.CharField(max_length=30, choices=[("terms", "Terms"), ("privacy", "Privacy"), ("dpa", "DPA")])
    version = models.CharField(max_length=40)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    accepted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "document", "version"], name="legal_acceptance_unique")]


class AuditLog(models.Model):
    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name="audit_logs")
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="audit_logs")
    action = models.CharField(max_length=100, db_index=True)
    method = models.CharField(max_length=10, blank=True, default="")
    path = models.CharField(max_length=500, blank=True, default="")
    entity_type = models.CharField(max_length=100, blank=True, default="")
    entity_id = models.CharField(max_length=100, blank=True, default="")
    metadata = models.JSONField(default=dict, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    request_id = models.UUIDField(default=uuid.uuid4, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["organization", "-created_at"], name="audit_org_time_idx")]


class AsyncJob(models.Model):
    class Status(models.TextChoices):
        QUEUED = "queued", "Queued"
        RUNNING = "running", "Running"
        DONE = "done", "Done"
        FAILED = "failed", "Failed"

    organization = models.ForeignKey(Organization, on_delete=models.CASCADE)
    requested_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.QUEUED)
    file = models.FileField(upload_to="tenant_jobs/", blank=True)
    checksum = models.CharField(max_length=64, blank=True, default="")
    size_bytes = models.PositiveBigIntegerField(default=0)
    error = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        abstract = True


class DataExport(AsyncJob):
    pass


class BackupRecord(AsyncJob):
    class Kind(models.TextChoices):
        AUTOMATIC = "automatic", "Automatic"
        MANUAL = "manual", "Manual"

    kind = models.CharField(max_length=20, choices=Kind.choices, default=Kind.MANUAL)
    restored_at = models.DateTimeField(null=True, blank=True)


class AccountDeletionRequest(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        CANCELLED = "cancelled", "Cancelled"
        COMPLETED = "completed", "Completed"

    organization = models.OneToOneField(Organization, on_delete=models.CASCADE, related_name="deletion_request")
    requested_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    scheduled_for = models.DateTimeField()
    confirmation_text = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)


class IntegrationConnection(models.Model):
    class Provider(models.TextChoices):
        WEBSITE_LEADS = "website_leads", "Website lead capture"
        RESEND = "resend", "Resend email"
        TWILIO_SMS = "twilio_sms", "Twilio SMS"
        TWILIO_VOICE = "twilio_voice", "Twilio Voice"
        GOOGLE_CALENDAR = "google_calendar", "Google Calendar"
        MICROSOFT_CALENDAR = "microsoft_calendar", "Microsoft Calendar"

    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name="connections")
    provider = models.CharField(max_length=40, choices=Provider.choices)
    is_enabled = models.BooleanField(default=False)
    configuration = models.JSONField(default=dict, blank=True)
    encrypted_secrets = models.TextField(blank=True, default="")
    last_tested_at = models.DateTimeField(null=True, blank=True)
    last_error = models.TextField(blank=True, default="")
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["organization", "provider"], name="connection_org_provider_unique")]
