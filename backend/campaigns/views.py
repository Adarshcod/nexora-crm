import hashlib
import hmac
import json
from datetime import datetime, timezone as datetime_timezone

from django.conf import settings
from django.db import transaction
from django.db.models import Count, Q
from django.http import HttpResponse
from django.utils import timezone
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsAdminOrAbove
from core.usage import enforce_limit, enforce_storage_limit
from leads.models import Lead

from .models import (
    Campaign,
    MessageLog,
    WAAutomationRule,
    WAAutomationRun,
    WATemplate,
    WhatsAppInboundMessage,
    WhatsAppIntegration,
    WhatsAppWebhookEvent,
)
from .media import canonical_content_type, validate_media_file
from .serializers import (
    CampaignDetailSerializer,
    CampaignSerializer,
    MessageLogSerializer,
    WAAutomationRuleSerializer,
    WAAutomationRunSerializer,
    WATemplateSerializer,
    WhatsAppInboundMessageSerializer,
    WhatsAppIntegrationSerializer,
)
from .services.wa_service import (
    WhatsAppServiceError,
    readiness,
    request as wa_request,
    upload_file as wa_upload_file,
)
from .tasks import dispatch_campaign

AUDIENCE_FILTERS = {"status", "city", "course", "contact_status", "assigned_to"}
META_TEMPLATE_STATUSES = {choice for choice, _ in WATemplate.Status.choices}


def eligible_leads(filters, organization):
    queryset = Lead.objects.filter(organization=organization, whatsapp_opt_in=True)
    for key, value in (filters or {}).items():
        if key in AUDIENCE_FILTERS and value not in (None, "", "all"):
            queryset = queryset.filter(**{key: value})
    return queryset


def _template_components(template_data):
    body = ""
    footer = ""
    header_type = WATemplate.HeaderType.NONE
    for component in template_data.get("components") or []:
        component_type = str(component.get("type", "")).upper()
        if component_type == "BODY":
            body = component.get("text", "")
        elif component_type == "FOOTER":
            footer = component.get("text", "")
        elif component_type == "HEADER":
            candidate = str(component.get("format", "NONE")).upper()
            if candidate in WATemplate.HeaderType.values:
                header_type = candidate
    return body, footer, header_type


def _json_form_value(data, key, fallback):
    value = data.get(key, fallback)
    if isinstance(value, str):
        try:
            return json.loads(value)
        except json.JSONDecodeError:
            return fallback
    return value


class WATemplateViewSet(viewsets.ModelViewSet):
    serializer_class = WATemplateSerializer
    permission_classes = [IsAdminOrAbove]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ["is_active", "status", "category", "language"]

    def get_queryset(self):
        return WATemplate.objects.filter(organization=self.request.user.organization)

    def create(self, request, *args, **kwargs):
        integration = WhatsAppIntegration.load(request.user.organization)
        input_data = request.data.copy()
        input_data["variables"] = _json_form_value(request.data, "variables", [])
        input_data["variable_examples"] = _json_form_value(
            request.data, "variable_examples", []
        )
        input_data.pop("header_sample", None)
        serializer = self.get_serializer(data=input_data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        header_type = data.get("header_type", WATemplate.HeaderType.NONE)
        header_handle = ""
        if header_type != WATemplate.HeaderType.NONE:
            sample = request.FILES.get("header_sample")
            if not sample:
                return Response(
                    {"header_sample": ["A sample file is required for Meta review."]},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            validate_media_file(sample, header_type)
            try:
                uploaded = wa_upload_file(
                    "/media/template-sample/",
                    sample.file,
                    filename=sample.name,
                    content_type=canonical_content_type(sample.name, header_type),
                    integration=integration,
                )
                header_handle = str(uploaded.get("handle") or "")
                if not header_handle:
                    raise WhatsAppServiceError("Meta did not return a template media handle")
            except WhatsAppServiceError as exc:
                return Response(
                    {"detail": str(exc), "provider_code": exc.code},
                    status=exc.status_code if 400 <= exc.status_code < 500 else status.HTTP_502_BAD_GATEWAY,
                )
        try:
            meta = wa_request(
                "POST",
                "/templates/",
                {
                    "name": data["name"],
                    "category": data["category"],
                    "language": data["language"],
                    "body_text": data["body_text"],
                    "header_type": header_type,
                    "header_handle": header_handle,
                    "footer_text": data.get("footer_text", ""),
                    "variable_examples": data.get("variable_examples", []),
                },
                integration=integration,
            )
        except WhatsAppServiceError as exc:
            return Response(
                {"detail": str(exc), "provider_code": exc.code},
                status=exc.status_code if 400 <= exc.status_code < 500 else status.HTTP_502_BAD_GATEWAY,
            )

        template = serializer.save(
            organization=request.user.organization,
            created_by=request.user,
            meta_template_id=str(meta.get("id", "")),
            status=str(meta.get("status", WATemplate.Status.PENDING)).upper(),
            synced_at=timezone.now(),
        )
        return Response(self.get_serializer(template).data, status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance.status == WATemplate.Status.APPROVED:
            allowed = {"display_name", "variables", "variable_examples", "is_active"}
            forbidden = set(request.data) - allowed
            if forbidden:
                return Response(
                    {"detail": "Approved Meta content cannot be edited. Create a new template instead."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
        return super().update(request, *args, **kwargs)

    @action(detail=False, methods=["post"], url_path="sync")
    def sync_templates(self, request):
        integration = WhatsAppIntegration.load(request.user.organization)
        try:
            remote = wa_request(
                "GET", "/templates/", integration=integration
            ).get("results", [])
        except WhatsAppServiceError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_502_BAD_GATEWAY)

        synced = 0
        for item in remote:
            body, footer, header_type = _template_components(item)
            template_status = str(item.get("status", "DISABLED")).upper()
            if template_status not in META_TEMPLATE_STATUSES:
                template_status = WATemplate.Status.DISABLED
            template_category = str(
                item.get("category", WATemplate.Category.MARKETING)
            ).upper()
            if template_category not in WATemplate.Category.values:
                template_category = WATemplate.Category.MARKETING
            existing = WATemplate.objects.filter(organization=request.user.organization, name=item.get("name", "")).first()
            variables = existing.variables if existing else []
            examples = existing.variable_examples if existing else []
            WATemplate.objects.update_or_create(
                organization=request.user.organization,
                name=item.get("name", ""),
                defaults={
                    "display_name": (existing.display_name if existing else item.get("name", "").replace("_", " ").title()),
                    "meta_template_id": str(item.get("id", "")),
                    "category": template_category,
                    "language": item.get("language", "en_US"),
                    "status": template_status,
                    "body_text": body,
                    "header_type": header_type,
                    "footer_text": footer,
                    "variables": variables,
                    "variable_examples": examples,
                    "rejection_reason": str(item.get("rejected_reason") or ""),
                    "synced_at": timezone.now(),
                },
            )
            synced += 1
        return Response({"detail": f"Synced {synced} templates from Meta.", "synced": synced})


class CampaignViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAdminOrAbove]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ["status", "campaign_type"]
    search_fields = ["name"]
    ordering_fields = ["created_at", "name", "status"]
    ordering = ["-created_at"]

    def get_serializer_class(self):
        return CampaignDetailSerializer if self.action == "retrieve" else CampaignSerializer

    def get_queryset(self):
        return Campaign.objects.filter(
            organization=self.request.user.organization
        ).select_related("template").prefetch_related("leads")

    def create(self, request, *args, **kwargs):
        upload = request.FILES.get("media_file")
        if upload:
            enforce_storage_limit(request.user.organization, upload.size)
        input_data = request.data.copy()
        input_data["audience_filters"] = _json_form_value(
            request.data, "audience_filters", {}
        )
        serializer = self.get_serializer(data=input_data)
        serializer.is_valid(raise_exception=True)
        with transaction.atomic():
            campaign = serializer.save(
                created_by=request.user, organization=request.user.organization
            )
            if not request.data.get("leads"):
                campaign.leads.set(
                    eligible_leads(campaign.audience_filters, request.user.organization)
                )
            if campaign.leads.count() == 0:
                transaction.set_rollback(True)
                return Response(
                    {"detail": "No opted-in leads match this audience."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
        return Response(self.get_serializer(campaign).data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=["post"], url_path="audience-preview")
    def audience_preview(self, request):
        queryset = eligible_leads(
            request.data.get("filters", {}), request.user.organization
        )
        return Response({"eligible_leads": queryset.count()})

    @action(detail=True, methods=["post"], url_path="dispatch")
    def send_campaign(self, request, pk=None):
        campaign = self.get_object()
        integration = WhatsAppIntegration.load(request.user.organization)
        if not integration.is_enabled:
            return Response(
                {"detail": "WhatsApp sending is disabled in Integration Settings."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if campaign.status != Campaign.Status.DRAFT:
            return Response({"detail": "Only draft campaigns can be dispatched."}, status=400)
        if campaign.template.status != WATemplate.Status.APPROVED:
            return Response({"detail": "The selected Meta template is not approved."}, status=400)

        recipient_count = campaign.leads.filter(whatsapp_opt_in=True).count()
        used_today = MessageLog.objects.filter(
            organization=request.user.organization,
            created_at__date=timezone.localdate(),
        ).count()
        if recipient_count == 0:
            return Response({"detail": "Campaign has no opted-in recipients."}, status=400)
        enforce_limit(request.user.organization, "monthly_messages", recipient_count)
        if used_today + recipient_count > integration.daily_limit:
            return Response(
                {
                    "detail": "Daily WhatsApp safety limit would be exceeded.",
                    "used_today": used_today,
                    "requested": recipient_count,
                    "daily_limit": integration.daily_limit,
                },
                status=status.HTTP_429_TOO_MANY_REQUESTS,
            )

        if campaign.scheduled_at and campaign.scheduled_at > timezone.now():
            dispatch_campaign.apply_async(args=[campaign.id], eta=campaign.scheduled_at)
            return Response({"detail": "Campaign scheduled.", "scheduled_at": campaign.scheduled_at}, status=202)
        dispatch_campaign.delay(campaign.id)
        return Response({"detail": "Campaign dispatch queued."}, status=202)

    @action(detail=True, methods=["get"])
    def stats(self, request, pk=None):
        campaign = self.get_object()
        counts = campaign.message_logs.aggregate(
            queued=Count("id", filter=Q(status=MessageLog.Status.QUEUED)),
            sent=Count("id", filter=Q(status=MessageLog.Status.SENT)),
            delivered=Count("id", filter=Q(status=MessageLog.Status.DELIVERED)),
            read=Count("id", filter=Q(status=MessageLog.Status.READ)),
            failed=Count("id", filter=Q(status=MessageLog.Status.FAILED)),
        )
        counts["total"] = campaign.message_logs.count()
        return Response(counts)

    @action(detail=True, methods=["get"])
    def messages(self, request, pk=None):
        logs = self.get_object().message_logs.select_related("lead")
        page = self.paginate_queryset(logs)
        serializer = MessageLogSerializer(page or logs, many=True)
        return self.get_paginated_response(serializer.data) if page is not None else Response(serializer.data)


class WhatsAppIntegrationView(APIView):
    permission_classes = [IsAdminOrAbove]

    def get(self, request):
        integration = WhatsAppIntegration.load(request.user.organization)
        used_today = MessageLog.objects.filter(
            organization=request.user.organization,
            created_at__date=timezone.localdate()
        ).exclude(status=MessageLog.Status.FAILED).count()
        inbound_today = WhatsAppInboundMessage.objects.filter(
            organization=request.user.organization,
            received_at__date=timezone.localdate()
        ).count()
        return Response(
            {
                **WhatsAppIntegrationSerializer(integration).data,
                "used_today": used_today,
                "remaining_today": max(integration.daily_limit - used_today, 0),
                "inbound_today": inbound_today,
                "provider": readiness(integration),
            }
        )

    def patch(self, request):
        integration = WhatsAppIntegration.load(request.user.organization)
        if "credentials" in request.data and request.user.role != "superadmin":
            return Response(
                {"detail": "Only the workspace owner can replace Meta credentials."},
                status=status.HTTP_403_FORBIDDEN,
            )
        serializer = WhatsAppIntegrationSerializer(integration, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save(updated_by=request.user)
        return Response(serializer.data)


class WhatsAppConnectionView(APIView):
    permission_classes = [IsAdminOrAbove]

    def post(self, request):
        operation = request.data.get("operation", "test")
        if operation not in {"test", "subscribe"}:
            return Response(
                {"operation": ["Choose either test or subscribe."]},
                status=status.HTTP_400_BAD_REQUEST,
            )
        path = "/templates/subscribe" if operation == "subscribe" else "/templates/connection"
        method = "POST" if operation == "subscribe" else "GET"
        try:
            result = wa_request(
                method,
                path,
                integration=WhatsAppIntegration.load(request.user.organization),
            )
        except WhatsAppServiceError as exc:
            return Response(
                {"connected": False, "detail": str(exc), "provider_code": exc.code},
                status=status.HTTP_502_BAD_GATEWAY,
            )
        return Response({"connected": True, "operation": operation, "provider": result})


class WhatsAppInboundViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = WhatsAppInboundMessageSerializer
    permission_classes = [IsAdminOrAbove]
    filter_backends = [SearchFilter]
    search_fields = ["phone", "contact_name", "text"]

    def get_queryset(self):
        return WhatsAppInboundMessage.objects.filter(
            organization=self.request.user.organization
        )


class WhatsAppWebhookView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request, workspace_slug=None):
        from core.crypto import decrypt_dict
        from core.models import Organization

        organization = Organization.objects.filter(slug=workspace_slug).first()
        integration = WhatsAppIntegration.objects.filter(
            organization=organization
        ).first()
        credentials = decrypt_dict(integration.encrypted_credentials) if integration and integration.encrypted_credentials else {}
        if (
            request.query_params.get("hub.mode") == "subscribe"
            and request.query_params.get("hub.verify_token")
            and hmac.compare_digest(
                request.query_params["hub.verify_token"],
                credentials.get("webhook_verify_token", ""),
            )
        ):
            return HttpResponse(request.query_params.get("hub.challenge", ""), content_type="text/plain")
        return Response({"detail": "Webhook verification failed."}, status=status.HTTP_403_FORBIDDEN)

    def post(self, request, workspace_slug=None):
        from core.crypto import decrypt_dict
        from core.models import Organization

        organization = Organization.objects.filter(slug=workspace_slug).first()
        if not organization:
            return Response({"detail": "Unknown workspace."}, status=404)
        integration = WhatsAppIntegration.objects.filter(organization=organization).first()
        credentials = decrypt_dict(integration.encrypted_credentials) if integration and integration.encrypted_credentials else {}
        raw = request.body
        signature = request.headers.get("X-Hub-Signature-256", "")
        expected = "sha256=" + hmac.new(
            credentials.get("app_secret", "").encode(), raw, hashlib.sha256
        ).hexdigest()
        if not credentials.get("app_secret") or not hmac.compare_digest(signature, expected):
            return Response({"detail": "Invalid webhook signature."}, status=status.HTTP_403_FORBIDDEN)
        event_key = hashlib.sha256(raw).hexdigest()
        try:
            payload = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            return Response(
                {"detail": "Webhook body must be valid JSON."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if not isinstance(payload, dict):
            return Response(
                {"detail": "Webhook body must be a JSON object."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        event, created = WhatsAppWebhookEvent.objects.get_or_create(
            organization=organization,
            event_key=event_key,
            defaults={"payload": payload},
        )
        if not created and event.processed:
            return Response({"status": "duplicate"})

        try:
            self._process_payload(payload, organization)
            event.processed = True
            event.processed_at = timezone.now()
            event.error = ""
            event.save(update_fields=["processed", "processed_at", "error"])
        except Exception as exc:
            event.error = str(exc)[:1000]
            event.save(update_fields=["error"])
            raise
        return Response({"status": "processed"})

    def _process_payload(self, payload, organization):
        for entry in payload.get("entry", []):
            for change in entry.get("changes", []):
                field = change.get("field", "")
                value = change.get("value", {})
                if field == "message_template_status_update":
                    template_id = str(value.get("message_template_id", ""))
                    template_status = str(value.get("event", value.get("status", ""))).upper()
                    if template_status not in META_TEMPLATE_STATUSES:
                        template_status = WATemplate.Status.DISABLED
                    WATemplate.objects.filter(
                        organization=organization, meta_template_id=template_id
                    ).update(
                        status=template_status,
                        rejection_reason=str(value.get("reason") or ""),
                        synced_at=timezone.now(),
                    )
                    continue
                self._process_statuses(value.get("statuses", []), organization)
                self._process_messages(value, organization)

    def _process_statuses(self, statuses, organization):
        rank = {"queued": 0, "sent": 1, "delivered": 2, "read": 3, "failed": 4}
        for item in statuses:
            message_id = item.get("id")
            new_status = item.get("status")
            if not message_id or new_status not in rank:
                continue
            log = MessageLog.objects.filter(
                organization=organization, wa_message_id=message_id
            ).first()
            if not log or rank.get(new_status, 0) < rank.get(log.status, 0):
                continue
            log.status = new_status
            event_time = timezone.now()
            if item.get("timestamp"):
                event_time = datetime.fromtimestamp(
                    int(item["timestamp"]), tz=datetime_timezone.utc
                )
            if new_status == MessageLog.Status.SENT:
                log.sent_at = log.sent_at or event_time
            elif new_status == MessageLog.Status.DELIVERED:
                log.delivered_at = event_time
            elif new_status == MessageLog.Status.READ:
                log.read_at = event_time
                log.delivered_at = log.delivered_at or event_time
            elif new_status == MessageLog.Status.FAILED:
                error = (item.get("errors") or [{}])[0]
                log.provider_error_code = str(error.get("code") or "")
                log.error_reason = str(error.get("title") or error.get("message") or "Delivery failed")
            log.provider_response = item
            log.save()

    def _process_messages(self, value, organization):
        contacts = value.get("contacts") or []
        contact_name = ""
        if contacts:
            contact_name = str((contacts[0].get("profile") or {}).get("name") or "")
        for item in value.get("messages", []):
            message_id = str(item.get("id") or "")
            if not message_id:
                continue
            message_type = item.get("type", "")
            message_data = item.get(message_type, {}) if message_type else {}
            received_at = timezone.now()
            if item.get("timestamp"):
                received_at = datetime.fromtimestamp(
                    int(item["timestamp"]), tz=datetime_timezone.utc
                )
            WhatsAppInboundMessage.objects.update_or_create(
                organization=organization,
                wa_message_id=message_id,
                defaults={
                    "phone": item.get("from", ""),
                    "contact_name": contact_name,
                    "message_type": message_type,
                    "text": str(message_data.get("body") or ""),
                    "raw_payload": item,
                    "received_at": received_at,
                },
            )


class WAAutomationRuleViewSet(viewsets.ModelViewSet):
    serializer_class = WAAutomationRuleSerializer
    permission_classes = [IsAdminOrAbove]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ["trigger", "is_active", "lead_source", "trigger_status"]
    search_fields = ["name", "template__display_name"]
    ordering_fields = ["created_at", "updated_at", "name"]
    ordering = ["-created_at"]

    def get_queryset(self):
        return WAAutomationRule.objects.filter(
            organization=self.request.user.organization
        ).select_related("template").annotate(
            run_count=Count("runs"),
            sent_count=Count("runs", filter=Q(runs__status=WAAutomationRun.Status.SENT)),
            failed_count=Count(
                "runs", filter=Q(runs__status=WAAutomationRun.Status.FAILED)
            ),
        )

    def perform_create(self, serializer):
        serializer.save(
            created_by=self.request.user,
            organization=self.request.user.organization,
        )

    def destroy(self, request, *args, **kwargs):
        rule = self.get_object()
        if rule.runs.exists():
            rule.is_active = False
            rule.save(update_fields=["is_active", "updated_at"])
            return Response(status=status.HTTP_204_NO_CONTENT)
        return super().destroy(request, *args, **kwargs)


class WAAutomationRunViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = WAAutomationRunSerializer
    permission_classes = [IsAdminOrAbove]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ["rule", "lead", "status"]
    search_fields = ["rule__name", "lead__name", "lead__phone", "event_key"]
    ordering_fields = ["created_at", "scheduled_for", "completed_at"]
    ordering = ["-created_at"]

    def get_queryset(self):
        return WAAutomationRun.objects.filter(
            organization=self.request.user.organization
        ).select_related(
            "rule", "rule__template", "lead", "message_log"
        )

    @action(detail=True, methods=["post"])
    def retry(self, request, pk=None):
        run = self.get_object()
        if run.status not in {
            WAAutomationRun.Status.FAILED,
            WAAutomationRun.Status.SKIPPED,
        }:
            return Response(
                {"detail": "Only failed or skipped runs can be retried."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if run.message_log_id:
            run.message_log.status = MessageLog.Status.QUEUED
            run.message_log.error_reason = ""
            run.message_log.provider_error_code = ""
            run.message_log.save(
                update_fields=["status", "error_reason", "provider_error_code"]
            )
        run.status = WAAutomationRun.Status.QUEUED
        run.scheduled_for = timezone.now()
        run.completed_at = None
        run.error_reason = ""
        run.save(
            update_fields=["status", "scheduled_for", "completed_at", "error_reason"]
        )
        from .tasks import send_automation_run

        transaction.on_commit(lambda: send_automation_run.delay(run.id), robust=True)
        return Response(self.get_serializer(run).data, status=status.HTTP_202_ACCEPTED)
