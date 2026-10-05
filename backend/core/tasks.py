import csv
import hashlib
import io
import json
import zipfile
from datetime import timedelta

from celery import shared_task
from django.core.files.base import ContentFile
from django.db import transaction
from django.utils import timezone


def _tenant_payload(organization):
    from campaigns.models import Campaign, MessageLog, WAAutomationRule, WATemplate, WebsiteLeadEvent
    from leads.models import Lead

    def rows(queryset, fields):
        return list(queryset.values(*fields))

    return {
        "schema_version": 1,
        "organization": {"id": str(organization.id), "name": organization.name, "slug": organization.slug},
        "exported_at": timezone.now().isoformat(),
        "leads": rows(Lead.objects.filter(organization=organization), ["id", "name", "phone", "email", "course", "city", "status", "source", "notes", "whatsapp_opt_in", "created_at", "updated_at"]),
        "templates": rows(WATemplate.objects.filter(organization=organization), ["id", "name", "display_name", "category", "language", "status", "body_text", "variables", "is_active"]),
        "campaigns": rows(Campaign.objects.filter(organization=organization), ["id", "name", "campaign_type", "status", "scheduled_at", "created_at"]),
        "message_logs": rows(MessageLog.objects.filter(organization=organization), ["id", "lead_id", "status", "recipient_phone", "created_at", "sent_at", "delivered_at", "read_at"]),
        "website_events": rows(WebsiteLeadEvent.objects.filter(organization=organization), ["id", "event_id", "event_type", "lead_id", "payload", "received_at"]),
        "automation_rules": rows(WAAutomationRule.objects.filter(organization=organization), ["id", "name", "template_id", "trigger", "trigger_status", "lead_source", "delay_minutes", "is_active"]),
    }


def _write_archive(job, payload, prefix):
    raw = json.dumps(payload, default=str, separators=(",", ":")).encode()
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("nexora-data.json", raw)
    content = buffer.getvalue()
    job.file.save(f"{prefix}-{job.organization.slug}-{timezone.now():%Y%m%d%H%M%S}.zip", ContentFile(content), save=False)
    job.checksum = hashlib.sha256(content).hexdigest()
    job.size_bytes = len(content)
    job.status = job.Status.DONE
    job.completed_at = timezone.now()
    job.expires_at = timezone.now() + timedelta(days=7)
    job.save()


@shared_task
def build_data_export(job_id):
    from .models import DataExport
    job = DataExport.objects.select_related("organization").get(pk=job_id)
    job.status = job.Status.RUNNING
    job.save(update_fields=["status"])
    try:
        _write_archive(job, _tenant_payload(job.organization), "export")
    except Exception as exc:
        job.status = job.Status.FAILED
        job.error = str(exc)[:1000]
        job.completed_at = timezone.now()
        job.save(update_fields=["status", "error", "completed_at"])
        raise


@shared_task
def build_backup(job_id):
    from .models import BackupRecord
    job = BackupRecord.objects.select_related("organization").get(pk=job_id)
    job.status = job.Status.RUNNING
    job.save(update_fields=["status"])
    try:
        _write_archive(job, _tenant_payload(job.organization), "backup")
    except Exception as exc:
        job.status = job.Status.FAILED
        job.error = str(exc)[:1000]
        job.completed_at = timezone.now()
        job.save(update_fields=["status", "error", "completed_at"])
        raise


@shared_task
def restore_backup(job_id):
    """Merge the portable records in a verified tenant backup into its workspace.

    Restore deliberately excludes immutable delivery logs and historical campaigns;
    those remain available in the archive but are not replayed into live systems.
    """
    from campaigns.models import WAAutomationRule, WATemplate
    from leads.models import Lead
    from .models import BackupRecord

    job = BackupRecord.objects.select_related("organization").get(pk=job_id)
    if job.status != job.Status.DONE or not job.file:
        raise ValueError("Only a completed backup can be restored.")
    with job.file.open("rb") as source:
        content = source.read()
    if not job.checksum or hashlib.sha256(content).hexdigest() != job.checksum:
        raise ValueError("Backup checksum verification failed.")
    with zipfile.ZipFile(io.BytesIO(content), "r") as archive:
        names = archive.namelist()
        if names != ["nexora-data.json"]:
            raise ValueError("Backup archive has an unexpected structure.")
        payload = json.loads(archive.read("nexora-data.json"))
    if payload.get("schema_version") != 1:
        raise ValueError("Backup schema version is not supported.")
    if str((payload.get("organization") or {}).get("id")) != str(job.organization_id):
        raise ValueError("Backup belongs to a different workspace.")

    organization = job.organization
    with transaction.atomic():
        for item in payload.get("leads") or []:
            identity = {}
            if item.get("phone"):
                identity["phone"] = item["phone"]
            elif item.get("email"):
                identity["email"] = item["email"]
            else:
                continue
            defaults = {
                key: item.get(key) or ""
                for key in ("name", "email", "course", "city", "notes")
            }
            defaults.update(
                status=item.get("status") or Lead.Status.NEW,
                source=item.get("source") or Lead.Source.OTHER,
                whatsapp_opt_in=bool(item.get("whatsapp_opt_in")),
            )
            Lead.objects.update_or_create(
                organization=organization, defaults=defaults, **identity
            )

        templates = {}
        for item in payload.get("templates") or []:
            template, _ = WATemplate.objects.update_or_create(
                organization=organization,
                name=item.get("name", "")[:255],
                defaults={
                    "display_name": (item.get("display_name") or item.get("name") or "Restored template")[:255],
                    "category": item.get("category") or WATemplate.Category.UTILITY,
                    "language": item.get("language") or "en_US",
                    "status": WATemplate.Status.LOCAL,
                    "body_text": item.get("body_text") or "",
                    "variables": item.get("variables") or [],
                    "is_active": bool(item.get("is_active", True)),
                },
            )
            templates[item.get("id")] = template

        for item in payload.get("automation_rules") or []:
            template = templates.get(item.get("template_id"))
            if not template:
                continue
            WAAutomationRule.objects.update_or_create(
                organization=organization,
                name=(item.get("name") or "Restored automation")[:255],
                defaults={
                    "template": template,
                    "trigger": item.get("trigger") or WAAutomationRule.Trigger.LEAD_CREATED,
                    "trigger_status": item.get("trigger_status") or "",
                    "lead_source": item.get("lead_source") or "",
                    "delay_minutes": max(int(item.get("delay_minutes") or 0), 0),
                    "is_active": False,
                },
            )
        job.restored_at = timezone.now()
        job.save(update_fields=["restored_at"])
    return {"restored": True, "backup_id": job.id}


@shared_task
def create_automatic_backups():
    from .models import BackupRecord, Organization
    for organization in Organization.objects.filter(status__in=[Organization.Status.TRIAL, Organization.Status.ACTIVE]):
        job = BackupRecord.objects.create(organization=organization, kind=BackupRecord.Kind.AUTOMATIC)
        build_backup.delay(job.id)


@shared_task
def cleanup_expired_tenant_archives():
    from .models import BackupRecord, DataExport

    cleaned = 0
    for model in (BackupRecord, DataExport):
        for job in model.objects.filter(
            expires_at__isnull=False, expires_at__lt=timezone.now()
        ).exclude(file=""):
            job.file.delete(save=False)
            job.file = ""
            job.save(update_fields=["file"])
            cleaned += 1
    return cleaned


@shared_task
def suspend_expired_trials():
    from .models import Organization

    return Organization.objects.filter(
        status=Organization.Status.TRIAL,
        trial_ends_at__isnull=False,
        trial_ends_at__lt=timezone.now(),
    ).update(status=Organization.Status.SUSPENDED)


@shared_task
def process_account_deletions():
    import stripe
    from django.conf import settings

    from .models import AccountDeletionRequest
    requests = AccountDeletionRequest.objects.filter(status="pending", scheduled_for__lte=timezone.now()).select_related("organization")
    count = 0
    for deletion in requests:
        subscription = getattr(deletion.organization, "subscription", None)
        if subscription and subscription.stripe_subscription_id:
            if not settings.STRIPE_SECRET_KEY:
                continue
            stripe.api_key = settings.STRIPE_SECRET_KEY
            try:
                stripe.Subscription.cancel(subscription.stripe_subscription_id)
            except stripe.error.StripeError:
                continue
        deletion.status = "completed"
        deletion.save(update_fields=["status"])
        deletion.organization.delete()
        count += 1
    return count


@shared_task
def send_password_reset_email(user_id, reset_url):
    import html

    from accounts.models import User
    from .email import send_transactional_email
    from .integrations import execute
    from .models import IntegrationConnection

    user = User.objects.get(pk=user_id)
    connection = IntegrationConnection.objects.filter(
        organization=user.organization,
        provider=IntegrationConnection.Provider.RESEND,
        is_enabled=True,
    ).first()
    if connection:
        execute(
            connection,
            {
                "to": user.email,
                "subject": "Reset your Nexora password",
                "html": (
                    "<h1>Reset your password</h1>"
                    "<p>This secure link expires automatically and can be used once.</p>"
                    f'<p><a href="{html.escape(reset_url)}">Reset password</a></p>'
                ),
            },
        )
        return
    send_transactional_email(to=user.email, subject="Reset your Nexora password", heading="Reset your password", message="This secure link expires automatically and can be used once.", action_url=reset_url, action_label="Reset password")
