from datetime import timedelta
import re

from celery import shared_task
from django.conf import settings
from django.core.cache import cache
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from .services.wa_service import (
    WhatsAppServiceError,
    request as wa_request,
    upload_file as wa_upload_file,
)


@shared_task
def dispatch_campaign(campaign_id):
    from .models import Campaign, MessageLog, WATemplate, WhatsAppIntegration

    try:
        campaign_org = Campaign.objects.only("organization_id").get(
            pk=campaign_id
        ).organization
    except Campaign.DoesNotExist:
        return
    WhatsAppIntegration.load(campaign_org)
    media_to_upload = False
    with transaction.atomic():
        integration = WhatsAppIntegration.objects.select_for_update().get(
            organization=campaign_org
        )
        try:
            campaign = Campaign.objects.select_for_update().select_related("template").get(
                id=campaign_id
            )
        except Campaign.DoesNotExist:
            return
        if campaign.status != Campaign.Status.DRAFT or not integration.is_enabled:
            return
        if campaign.template.status != WATemplate.Status.APPROVED:
            campaign.status = Campaign.Status.FAILED
            campaign.save(update_fields=["status"])
            return

        leads = list(campaign.leads.filter(whatsapp_opt_in=True).only("id", "phone"))
        used_today = MessageLog.objects.filter(
            organization=campaign_org,
            created_at__date=timezone.localdate()
        ).count()
        if not leads or used_today + len(leads) > integration.daily_limit:
            campaign.status = Campaign.Status.FAILED
            campaign.save(update_fields=["status"])
            return

        if campaign.template.header_type != WATemplate.HeaderType.NONE:
            if not campaign.media_file:
                campaign.status = Campaign.Status.FAILED
                campaign.save(update_fields=["status"])
                return
            campaign.status = Campaign.Status.PREPARING
            campaign.save(update_fields=["status"])
            media_to_upload = True

    if media_to_upload:
        try:
            campaign.refresh_from_db()
            with campaign.media_file.open("rb") as media:
                uploaded = wa_upload_file(
                    "/media/runtime/",
                    media,
                    filename=campaign.media_original_name,
                    content_type=_media_content_type(
                        campaign.media_original_name, campaign.media_type
                    ),
                    integration=integration,
                )
            media_id = str(uploaded.get("media_id") or "")
            if not media_id:
                raise WhatsAppServiceError("Meta did not return a media ID")
        except (OSError, WhatsAppServiceError):
            Campaign.objects.filter(
                id=campaign_id, status=Campaign.Status.PREPARING
            ).update(status=Campaign.Status.FAILED)
            return

    with transaction.atomic():
        integration = WhatsAppIntegration.objects.select_for_update().get(
            organization=campaign_org
        )
        campaign = Campaign.objects.select_for_update().select_related("template").get(
            id=campaign_id
        )
        expected_status = Campaign.Status.PREPARING if media_to_upload else Campaign.Status.DRAFT
        if campaign.status != expected_status or not integration.is_enabled:
            return
        if media_to_upload:
            campaign.meta_media_id = media_id

        leads = list(campaign.leads.filter(whatsapp_opt_in=True).only("id", "phone"))
        used_today = MessageLog.objects.filter(
            organization=campaign_org,
            created_at__date=timezone.localdate()
        ).count()
        if not leads or used_today + len(leads) > integration.daily_limit:
            campaign.status = Campaign.Status.FAILED
            campaign.save(update_fields=["status"])
            return

        from core.usage import usage_snapshot

        plan_usage = usage_snapshot(campaign_org)["monthly_messages"]
        if plan_usage["used"] + len(leads) > plan_usage["limit"]:
            campaign.status = Campaign.Status.FAILED
            campaign.save(update_fields=["status"])
            return

        MessageLog.objects.bulk_create(
            [
                MessageLog(
                    organization=campaign_org,
                    campaign=campaign,
                    lead=lead,
                    recipient_phone=lead.phone,
                    status=MessageLog.Status.QUEUED,
                )
                for lead in leads
            ],
            ignore_conflicts=True,
        )
        campaign.status = Campaign.Status.RUNNING
        update_fields = ["status"]
        if media_to_upload:
            update_fields.append("meta_media_id")
        campaign.save(update_fields=update_fields)
        log_ids = list(
            campaign.message_logs.filter(status=MessageLog.Status.QUEUED).values_list(
                "id", flat=True
            )
        )
        send_rate = integration.messages_per_second

    for index, log_id in enumerate(log_ids):
        send_single_wa_message.apply_async(
            args=[log_id],
            countdown=index / max(send_rate, 1),
        )


@shared_task(bind=True, max_retries=5, rate_limit="20/s")
def send_single_wa_message(self, log_id):
    from .models import MessageLog, WhatsAppIntegration

    try:
        log = MessageLog.objects.select_related(
            "lead", "campaign", "campaign__template"
        ).get(id=log_id)
    except MessageLog.DoesNotExist:
        return
    if log.status != MessageLog.Status.QUEUED:
        return

    template = log.campaign.template
    integration = WhatsAppIntegration.load(log.organization)
    lead = log.lead
    parameters = [str(getattr(lead, field_name, "") or "") for field_name in template.variables]
    payload = {
        "phone": lead.phone,
        "template": template.name,
        "language": template.language,
        "parameters": parameters,
        "log_id": log.id,
    }
    if template.header_type != template.HeaderType.NONE:
        payload.update(
            {
                "header_media_type": template.header_type,
                "header_media_id": log.campaign.meta_media_id,
                "header_filename": log.campaign.media_original_name,
            }
        )
    log.attempts += 1
    log.last_attempt_at = timezone.now()
    log.request_payload = {
        "template": template.name,
        "language": template.language,
        "parameter_count": len(parameters),
        "media_type": template.header_type,
    }
    log.save(update_fields=["attempts", "last_attempt_at", "request_payload"])

    try:
        data = wa_request("POST", "/send/", payload, integration=integration)
        message_id = str(data.get("message_id") or "").strip()
        if not message_id:
            raise WhatsAppServiceError("Meta did not return a message ID")
        log.wa_message_id = message_id
        log.status = MessageLog.Status.SENT
        log.sent_at = timezone.now()
        log.provider_response = {"accepted": True, "message_id": message_id}
        log.error_reason = ""
        log.provider_error_code = ""
        log.save(
            update_fields=[
                "wa_message_id",
                "status",
                "sent_at",
                "provider_response",
                "error_reason",
                "provider_error_code",
            ]
        )
    except WhatsAppServiceError as exc:
        retryable = exc.status_code == 429 or exc.status_code >= 500
        if retryable and self.request.retries < self.max_retries:
            countdown = min(30 * (2 ** self.request.retries), 900)
            raise self.retry(exc=exc, countdown=countdown)
        log.status = MessageLog.Status.FAILED
        log.error_reason = str(exc)[:1000]
        log.provider_error_code = exc.code
        log.save(update_fields=["status", "error_reason", "provider_error_code"])
    finally:
        check_campaign_completion.delay(log.campaign_id)


@shared_task(bind=True, max_retries=5, rate_limit="20/s")
def send_automation_run(self, run_id):
    from .models import (
        MessageLog,
        WAAutomationRun,
        WATemplate,
        WhatsAppIntegration,
    )

    with transaction.atomic():
        try:
            run = (
                WAAutomationRun.objects.select_for_update()
                .select_related("rule", "rule__template", "lead", "message_log")
                .get(pk=run_id)
            )
        except WAAutomationRun.DoesNotExist:
            return
        if run.status != WAAutomationRun.Status.QUEUED:
            return
        if run.scheduled_for > timezone.now():
            send_automation_run.apply_async(args=[run.id], eta=run.scheduled_for)
            return

        organization = run.organization
        WhatsAppIntegration.load(organization)
        integration = WhatsAppIntegration.objects.select_for_update().get(
            organization=organization
        )
        rule = run.rule
        template = rule.template
        lead = run.lead

        skip_reason = ""
        if not integration.is_enabled:
            skip_reason = "WhatsApp sending is disabled"
        elif not rule.is_active:
            skip_reason = "Automation rule is inactive"
        elif template.status != WATemplate.Status.APPROVED or not template.is_active:
            skip_reason = "Template is not active and Meta-approved"
        elif template.header_type != WATemplate.HeaderType.NONE:
            skip_reason = "Automations require a text-only template"
        elif not lead.whatsapp_opt_in:
            skip_reason = "Lead has no recorded WhatsApp consent"
        elif not lead.phone:
            skip_reason = "Lead has no phone number"

        if skip_reason:
            run.status = WAAutomationRun.Status.SKIPPED
            run.error_reason = skip_reason
            run.completed_at = timezone.now()
            run.save(update_fields=["status", "error_reason", "completed_at"])
            return

        used_today = MessageLog.objects.filter(
            organization=organization,
            created_at__date=timezone.localdate()
        ).exclude(status=MessageLog.Status.FAILED).count()
        if used_today >= integration.daily_limit:
            run.status = WAAutomationRun.Status.FAILED
            run.error_reason = "Daily WhatsApp safety limit has been reached"
            run.completed_at = timezone.now()
            run.save(update_fields=["status", "error_reason", "completed_at"])
            return
        from core.usage import usage_snapshot

        plan_usage = usage_snapshot(organization)["monthly_messages"]
        if plan_usage["used"] >= plan_usage["limit"]:
            run.status = WAAutomationRun.Status.FAILED
            run.error_reason = "Monthly plan message limit has been reached"
            run.completed_at = timezone.now()
            run.save(update_fields=["status", "error_reason", "completed_at"])
            return

        log = run.message_log
        if log is None:
            log = MessageLog.objects.create(
                organization=organization,
                lead=lead,
                recipient_phone=lead.phone,
                status=MessageLog.Status.QUEUED,
            )
            run.message_log = log
        run.status = WAAutomationRun.Status.PROCESSING
        run.started_at = run.started_at or timezone.now()
        run.error_reason = ""
        run.save(
            update_fields=["message_log", "status", "started_at", "error_reason"]
        )

    parameters = [
        str(getattr(lead, field_name, "") or "") for field_name in template.variables
    ]
    payload = {
        "phone": lead.phone,
        "template": template.name,
        "language": template.language,
        "parameters": parameters,
        "log_id": log.id,
    }
    log.attempts += 1
    log.last_attempt_at = timezone.now()
    log.request_payload = {
        "automation_rule_id": rule.id,
        "template": template.name,
        "language": template.language,
        "parameter_count": len(parameters),
    }
    log.save(update_fields=["attempts", "last_attempt_at", "request_payload"])

    try:
        data = wa_request("POST", "/send/", payload, integration=integration)
        message_id = str(data.get("message_id") or "").strip()
        if not message_id:
            raise WhatsAppServiceError("Meta did not return a message ID")
        now = timezone.now()
        log.wa_message_id = message_id
        log.status = MessageLog.Status.SENT
        log.sent_at = now
        log.provider_response = {"accepted": True, "message_id": message_id}
        log.error_reason = ""
        log.provider_error_code = ""
        log.save(
            update_fields=[
                "wa_message_id",
                "status",
                "sent_at",
                "provider_response",
                "error_reason",
                "provider_error_code",
            ]
        )
        WAAutomationRun.objects.filter(pk=run_id).update(
            status=WAAutomationRun.Status.SENT,
            completed_at=now,
            error_reason="",
        )
    except WhatsAppServiceError as exc:
        retryable = exc.status_code == 429 or exc.status_code >= 500
        if retryable and self.request.retries < self.max_retries:
            WAAutomationRun.objects.filter(pk=run_id).update(
                status=WAAutomationRun.Status.QUEUED,
                error_reason=str(exc)[:1000],
            )
            raise self.retry(
                exc=exc,
                countdown=min(30 * (2 ** self.request.retries), 900),
            )
        now = timezone.now()
        log.status = MessageLog.Status.FAILED
        log.error_reason = str(exc)[:1000]
        log.provider_error_code = exc.code
        log.save(update_fields=["status", "error_reason", "provider_error_code"])
        WAAutomationRun.objects.filter(pk=run_id).update(
            status=WAAutomationRun.Status.FAILED,
            completed_at=now,
            error_reason=str(exc)[:1000],
        )


@shared_task
def dispatch_due_automation_runs():
    from .models import WAAutomationRun

    run_ids = list(
        WAAutomationRun.objects.filter(
            status=WAAutomationRun.Status.QUEUED,
            scheduled_for__lte=timezone.now(),
        )
        .order_by("scheduled_for")
        .values_list("id", flat=True)[:500]
    )
    for run_id in run_ids:
        send_automation_run.delay(run_id)
    return len(run_ids)


@shared_task
def check_campaign_completion(campaign_id):
    from .models import Campaign, MessageLog

    try:
        campaign = Campaign.objects.get(id=campaign_id)
    except Campaign.DoesNotExist:
        return
    if campaign.status != Campaign.Status.RUNNING:
        return
    if campaign.message_logs.filter(status=MessageLog.Status.QUEUED).exists():
        return
    campaign.status = (
        Campaign.Status.FAILED
        if campaign.message_logs.filter(status=MessageLog.Status.FAILED).exists()
        else Campaign.Status.DONE
    )
    campaign.save(update_fields=["status"])


def _media_content_type(filename, media_type):
    from .media import canonical_content_type

    return canonical_content_type(filename, media_type)


@shared_task
def dispatch_scheduled_campaigns():
    from .models import Campaign

    campaign_ids = Campaign.objects.filter(
        status=Campaign.Status.DRAFT,
        scheduled_at__isnull=False,
        scheduled_at__lte=timezone.now(),
        scheduled_at__gte=timezone.now() - timedelta(days=1),
    ).values_list("id", flat=True)
    for campaign_id in campaign_ids:
        dispatch_campaign.delay(campaign_id)


@shared_task(bind=True, max_retries=5)
def send_website_event_alert(self, event_pk):
    from .models import (
        MessageLog,
        WATemplate,
        WebsiteLeadEvent,
        WhatsAppIntegration,
    )

    lock_key = f"website-event-alert:{event_pk}"
    if not cache.add(lock_key, "1", timeout=300):
        return
    try:
        try:
            event = WebsiteLeadEvent.objects.get(pk=event_pk)
        except WebsiteLeadEvent.DoesNotExist:
            return
        organization = event.organization
        WhatsAppIntegration.load(organization)
        with transaction.atomic():
            integration = WhatsAppIntegration.objects.select_for_update().get(
                organization=organization
            )
            log, _ = MessageLog.objects.get_or_create(
                website_event=event,
                defaults={
                    "organization": organization,
                    "recipient_phone": integration.website_alert_phone,
                    "status": MessageLog.Status.QUEUED,
                },
            )
            used_today = MessageLog.objects.filter(
                organization=organization,
                created_at__date=timezone.localdate()
            ).exclude(status=MessageLog.Status.FAILED).count()
            from core.usage import usage_snapshot

            plan_usage = usage_snapshot(organization)["monthly_messages"]
            if (
                not integration.website_alerts_enabled
                or used_today > integration.daily_limit
                or plan_usage["used"] > plan_usage["limit"]
            ):
                log.status = MessageLog.Status.FAILED
                log.error_reason = (
                    "Website WhatsApp alerts are disabled"
                    if not integration.website_alerts_enabled
                    else "Daily WhatsApp safety limit has been reached"
                    if used_today > integration.daily_limit
                    else "Monthly plan message limit has been reached"
                )
                log.save(update_fields=["status", "error_reason"])
                return
        if log.wa_message_id or log.status in {
            MessageLog.Status.SENT,
            MessageLog.Status.DELIVERED,
            MessageLog.Status.READ,
        }:
            return
        if not all([integration.website_alert_phone, integration.website_alert_template]):
            log.status = MessageLog.Status.FAILED
            log.error_reason = "Website alert settings are incomplete"
            log.save(update_fields=["status", "error_reason"])
            return
        configured_template = WATemplate.objects.filter(
            organization=organization,
            name=integration.website_alert_template,
            status=WATemplate.Status.APPROVED,
            is_active=True,
        ).first()
        fallback_template = WATemplate.objects.filter(
            organization=organization,
            name="nexora_new_enquiry",
            status=WATemplate.Status.APPROVED,
            is_active=True,
        ).first()
        selected_template = configured_template or fallback_template
        if not selected_template:
            log.status = MessageLog.Status.FAILED
            log.error_reason = "No approved website alert template is active in CRM"
            log.save(update_fields=["status", "error_reason"])
            return

        summary = build_website_event_summary(event.payload)
        try:
            parameters = build_website_alert_parameters(selected_template, event, summary)
        except ValueError as exc:
            log.status = MessageLog.Status.FAILED
            log.error_reason = str(exc)
            log.save(update_fields=["status", "error_reason"])
            return
        log.attempts += 1
        log.last_attempt_at = timezone.now()
        log.request_payload = {
            "template": selected_template.name,
            "language": selected_template.language,
            "parameter_count": len(parameters),
            "website_event_id": event.event_id,
        }
        log.save(update_fields=["attempts", "last_attempt_at", "request_payload"])
        try:
            response = wa_request(
                "POST",
                "/send/",
                {
                    "phone": integration.website_alert_phone,
                    "template": selected_template.name,
                    "language": selected_template.language,
                    "parameters": parameters,
                    "log_id": log.id,
                },
                integration=integration,
            )
            message_id = str(response.get("message_id") or "")
            if not message_id:
                raise WhatsAppServiceError("Meta did not return a message ID")
            log.wa_message_id = message_id
            log.status = MessageLog.Status.SENT
            log.sent_at = timezone.now()
            log.provider_response = {"accepted": True, "message_id": message_id}
            log.error_reason = ""
            log.provider_error_code = ""
            log.save(
                update_fields=[
                    "wa_message_id", "status", "sent_at", "provider_response",
                    "error_reason", "provider_error_code",
                ]
            )
        except WhatsAppServiceError as exc:
            if (exc.status_code == 429 or exc.status_code >= 500) and self.request.retries < self.max_retries:
                raise self.retry(
                    exc=exc, countdown=min(30 * (2 ** self.request.retries), 900)
                )
            log.status = MessageLog.Status.FAILED
            log.error_reason = str(exc)[:1000]
            log.provider_error_code = exc.code
            log.save(update_fields=["status", "error_reason", "provider_error_code"])
    finally:
        cache.delete(lock_key)


@shared_task
def retry_website_event_alerts():
    from .models import MessageLog, WebsiteLeadEvent

    cutoff = timezone.now() - timedelta(days=30)
    event_ids = list(
        WebsiteLeadEvent.objects.filter(received_at__gte=cutoff)
        .filter(
            Q(notification__isnull=True)
            | Q(
                notification__status=MessageLog.Status.FAILED,
                notification__attempts__lt=12,
            )
        )
        .order_by("received_at")
        .values_list("pk", flat=True)[:200]
    )
    for event_id in event_ids:
        send_website_event_alert.delay(event_id)
    return len(event_ids)


def build_website_event_summary(payload, max_length=700):
    details = payload.get("details") if isinstance(payload, dict) else {}
    values = []

    def visit(value, path=""):
        if isinstance(value, dict):
            for key in sorted(value, key=lambda item: str(item).lower()):
                normalized = re.sub(r"[^a-z0-9]", "", str(key).lower())
                if any(
                    marker in normalized
                    for marker in ("password", "secret", "token", "otp", "cvv", "cvc", "cardnumber")
                ):
                    continue
                visit(value[key], f"{path} {key}".strip())
        elif isinstance(value, list):
            scalar_items = [str(item).strip() for item in value if isinstance(item, (str, int, float, bool)) and str(item).strip()]
            if scalar_items and path:
                values.append((path, ", ".join(scalar_items)))
            for index, item in enumerate(value):
                if isinstance(item, (dict, list)):
                    visit(item, f"{path} {index + 1}".strip())
        elif value not in (None, "") and path:
            values.append((path, str(value).strip()))

    visit(details if isinstance(details, (dict, list)) else {})
    def human_label(key):
        return re.sub(r"[_\s]+", " ", key).strip().title()

    parts = [f"{human_label(key)}: {value}" for key, value in values if value]
    reference_id = str(payload.get("reference_id") or "").strip() if isinstance(payload, dict) else ""
    if reference_id:
        parts.append(f"Reference: {reference_id}")
    summary = " | ".join(parts) or "No additional details"
    admin_url = settings.WEBSITE_EVENTS_ADMIN_URL.strip()
    if admin_url:
        suffix = f" | CRM: {admin_url}"
        if len(summary) + len(suffix) <= max_length:
            summary += suffix
    return summary[:max_length]


def clean_template_parameter(value, max_length=900):
    """Keep user-entered text within Meta's template-parameter constraints."""
    cleaned = re.sub(r"\s+", " ", str(value or "")).strip()
    return cleaned[:max_length] or "Not provided"


def build_website_alert_parameters(template, event, summary):
    """Build positional values from the approved template body, not its local name."""
    indexes = [
        int(value)
        for value in re.findall(r"{{\s*(\d+)\s*}}", template.body_text or "")
    ]
    expected_count = max(indexes, default=0)
    compact = [
        event.get_event_type_display(),
        event.name or event.email,
        event.phone,
        summary,
    ]
    detailed = [
        event.payload.get("reference_id") or event.event_id,
        event.name,
        event.email,
        event.phone,
        event.get_event_type_display(),
        summary,
    ]
    if expected_count == 4:
        values = compact
    elif expected_count == 6:
        values = detailed
    else:
        raise ValueError(
            f"Approved website alert template must contain 4 or 6 body parameters; found {expected_count}."
        )
    return [clean_template_parameter(value) for value in values]
