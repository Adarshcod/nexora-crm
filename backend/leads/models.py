from django.conf import settings
from django.db import models


class Lead(models.Model):
    class ContactStatus(models.TextChoices):
        NOT_CONTACTED = "not_contacted", "Not Contacted"
        ATTEMPTED = "attempted", "Attempted"
        CONTACTED = "contacted", "Contacted"

    class Status(models.TextChoices):
        NEW = "new", "New"
        ATTEMPTED = "attempted", "Attempted"
        CONNECTED = "connected", "Connected"
        HOT = "hot", "Hot"
        WARM = "warm", "Warm"
        DEMO_SCHEDULED = "demo_scheduled", "Demo Scheduled"
        DEMO_DONE = "demo_done", "Demo Done"
        ADMITTED = "admitted", "Admitted"
        NOT_INTERESTED = "not_interested", "Not Interested"
        LOST = "lost", "Lost"

    class Source(models.TextChoices):
        MANUAL = "manual", "Manual"
        IMPORT = "import", "Import"
        WEBSITE = "website", "Website"
        REFERRAL = "referral", "Referral"
        OTHER = "other", "Other"

    organization = models.ForeignKey("core.Organization", on_delete=models.CASCADE, related_name="leads")
    name = models.CharField(max_length=255)
    phone = models.CharField(max_length=15, null=True, blank=True)
    email = models.EmailField(blank=True, default="")
    course = models.CharField(max_length=255, blank=True, default="")
    city = models.CharField(max_length=255, blank=True, default="")
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.NEW
    )
    source = models.CharField(
        max_length=20, choices=Source.choices, default=Source.MANUAL
    )
    notes = models.TextField(blank=True, default="")
    whatsapp_opt_in = models.BooleanField(default=False, db_index=True)
    whatsapp_opted_in_at = models.DateTimeField(null=True, blank=True)
    whatsapp_opt_in_source = models.CharField(max_length=100, blank=True, default="")
    contact_status = models.CharField(
        max_length=20,
        choices=ContactStatus.choices,
        default=ContactStatus.NOT_CONTACTED,
    )
    contacted_at = models.DateTimeField(null=True, blank=True)
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_leads",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="created_leads",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status"], name="leads_lead_status_idx"),
            models.Index(fields=["assigned_to"], name="leads_lead_assigned_idx"),
            models.Index(fields=["phone"], name="leads_lead_phone_idx"),
            models.Index(
                fields=["contact_status"], name="leads_lead_contact_idx"
            ),
        ]
        constraints = [models.UniqueConstraint(fields=["organization", "phone"], name="lead_org_phone_unique")]

    def __str__(self):
        return f"{self.name} ({self.phone})"


class DataImport(models.Model):
    class Status(models.TextChoices):
        PROCESSING = "processing", "Processing"
        DONE = "done", "Done"
        FAILED = "failed", "Failed"

    organization = models.ForeignKey("core.Organization", on_delete=models.CASCADE, related_name="data_imports")
    file_name = models.CharField(max_length=255)
    file = models.FileField(upload_to="imports/")
    total_rows = models.PositiveIntegerField(default=0)
    imported = models.PositiveIntegerField(default=0)
    updated = models.PositiveIntegerField(default=0)
    skipped = models.PositiveIntegerField(default=0)
    errors = models.PositiveIntegerField(default=0)
    error_log = models.JSONField(default=list, blank=True)
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.PROCESSING
    )
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="data_imports",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.file_name} ({self.status})"


class Note(models.Model):
    lead = models.ForeignKey(Lead, on_delete=models.CASCADE, related_name="lead_notes")
    text = models.TextField()
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="notes_created",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Note on {self.lead.name} by {self.created_by}"


class Reminder(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        COMPLETED = "completed", "Completed"
        DISMISSED = "dismissed", "Dismissed"
        OVERDUE = "overdue", "Overdue"

    lead = models.ForeignKey(Lead, on_delete=models.CASCADE, related_name="reminders")
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="reminders",
    )
    note = models.TextField()
    reminder_at = models.DateTimeField(db_index=True)
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.PENDING
    )
    notified = models.BooleanField(default=False)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="reminders_created",
    )
    completed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["reminder_at"]
        indexes = [
            models.Index(fields=["status", "reminder_at"], name="leads_rem_status_time_idx"),
            models.Index(fields=["assigned_to", "status"], name="leads_rem_assigned_idx"),
        ]

    def __str__(self):
        return f"Reminder: {self.lead.name} at {self.reminder_at}"


class Activity(models.Model):
    class ActionType(models.TextChoices):
        LEAD_CREATED = "lead_created", "Lead Created"
        LEAD_UPDATED = "lead_updated", "Lead Updated"
        STATUS_CHANGED = "status_changed", "Status Changed"
        NOTE_ADDED = "note_added", "Note Added"
        REMINDER_CREATED = "reminder_created", "Reminder Created"
        REMINDER_COMPLETED = "reminder_completed", "Reminder Completed"
        ASSIGNED = "assigned", "Lead Assigned"
        CAMPAIGN_SENT = "campaign_sent", "Campaign Sent"
        IMPORTED = "imported", "Lead Imported"
        WEBSITE_ACTIVITY = "website_activity", "Website Activity"
        WEBSITE_ACTION_UPDATED = "website_action_updated", "Website Action Updated"

    lead = models.ForeignKey(Lead, on_delete=models.CASCADE, related_name="activities")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="activities",
    )
    action_type = models.CharField(max_length=30, choices=ActionType.choices)
    description = models.TextField()
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name_plural = "activities"
        indexes = [
            models.Index(fields=["lead", "-created_at"], name="leads_act_lead_time_idx"),
        ]

    def __str__(self):
        return f"{self.action_type}: {self.lead.name}"


class CustomField(models.Model):
    class FieldType(models.TextChoices):
        TEXT = "text", "Text"
        TEXTAREA = "textarea", "Text Area"
        DROPDOWN = "dropdown", "Dropdown"
        CHECKBOX = "checkbox", "Checkbox"
        RADIO = "radio", "Radio"
        NUMBER = "number", "Number"
        DATE = "date", "Date"
        EMAIL = "email", "Email"

    organization = models.ForeignKey("core.Organization", on_delete=models.CASCADE, related_name="custom_fields")
    label = models.CharField(max_length=255)
    field_type = models.CharField(max_length=20, choices=FieldType.choices)
    placeholder = models.CharField(max_length=255, blank=True, default="")
    required = models.BooleanField(default=False)
    options = models.JSONField(default=list, blank=True, help_text="Options for dropdown/radio/checkbox")
    default_value = models.CharField(max_length=255, blank=True, default="")
    order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="custom_fields_created",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["order", "id"]

    def __str__(self):
        return f"{self.label} ({self.field_type})"


class CustomFieldValue(models.Model):
    lead = models.ForeignKey(Lead, on_delete=models.CASCADE, related_name="custom_values")
    field = models.ForeignKey(CustomField, on_delete=models.CASCADE, related_name="values")
    value = models.TextField(blank=True, default="")

    class Meta:
        unique_together = [("lead", "field")]
        ordering = ["field__order"]

    def __str__(self):
        return f"{self.field.label}: {self.value}"
