import hashlib
import hmac
import json
import re
import time
from urllib.parse import urlparse

from django.conf import settings
from django.db import IntegrityError, transaction
from django.utils import timezone
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.filters import SearchFilter
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsAdminOrAbove
from leads.models import Activity, Lead

from .models import MessageLog, WebsiteLeadEvent

MAX_EVENT_BYTES = 64 * 1024
MAX_CLOCK_SKEW_SECONDS = 300
EVENT_ID_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{7,127}$")
FORBIDDEN_KEYS = {"card_number", "cvv", "cvc", "otp", "access_token", "secret", "password"}

DEFAULT_REQUIRED_ACTIONS = {
    WebsiteLeadEvent.EventType.CONTACT_ENQUIRY: "Contact the lead and respond to the enquiry",
    WebsiteLeadEvent.EventType.MEMBERSHIP_ENQUIRY: "Contact the lead about community membership",
    WebsiteLeadEvent.EventType.MEMBERSHIP_REGISTRATION: "Review the membership registration and follow up",
    WebsiteLeadEvent.EventType.MEMBERSHIP_PAYMENT_CONFIRMED: "Verify payment and complete membership onboarding",
    WebsiteLeadEvent.EventType.COURSE_ENQUIRY: "Contact the lead about the requested course",
    WebsiteLeadEvent.EventType.COURSE_REGISTRATION: "Review the course registration and follow up",
    WebsiteLeadEvent.EventType.COURSE_PAYMENT_CONFIRMED: "Verify payment and complete course onboarding",
    WebsiteLeadEvent.EventType.COMPETITION_SPONSOR_ENQUIRY: "Review the sponsorship enquiry and respond",
    WebsiteLeadEvent.EventType.COMPETITION_VOLUNTEER_REGISTRATION: "Review the volunteer registration",
    WebsiteLeadEvent.EventType.COMPETITION_REGISTRATION: "Review the competition registration",
    WebsiteLeadEvent.EventType.COMPETITION_PAYMENT_CONFIRMED: "Verify the competition payment and registration",
    WebsiteLeadEvent.EventType.STORE_QUESTION: "Respond to the store question",
    WebsiteLeadEvent.EventType.STORE_ENQUIRY: "Respond to the store enquiry",
    WebsiteLeadEvent.EventType.STORE_PURCHASE_CONFIRMED: "Verify the order and begin fulfilment",
}


def normalize_indian_phone(value):
    digits = re.sub(r"\D", "", str(value or ""))
    if len(digits) == 10:
        return f"+91{digits}"
    if len(digits) == 12 and digits.startswith("91"):
        return f"+{digits}"
    raise serializers.ValidationError("Enter a valid Indian mobile number.")


def contains_forbidden_key(value):
    if isinstance(value, dict):
        return any(str(key).lower() in FORBIDDEN_KEYS or contains_forbidden_key(item) for key, item in value.items())
    if isinstance(value, list):
        return any(contains_forbidden_key(item) for item in value)
    return False


def required_action_for(event_type, details):
    supplied = (
        details.get("required_action")
        or details.get("action_required")
        or details.get("next_action")
    )
    if supplied is not None and not isinstance(supplied, (dict, list)):
        supplied = str(supplied).strip()
        if supplied:
            return supplied[:255]
    return DEFAULT_REQUIRED_ACTIONS[event_type]


def attach_website_event_activity(event):
    if not event.lead_id:
        return
    Activity.objects.get_or_create(
        lead_id=event.lead_id,
        action_type=Activity.ActionType.WEBSITE_ACTIVITY,
        metadata__event_id=event.event_id,
        defaults={
            "user": None,
            "description": f"Website activity: {event.get_event_type_display()}",
            "metadata": {
                "event_id": event.event_id,
                "event_type": event.event_type,
                "source_url": event.payload.get("source_url", ""),
                "reference_id": event.payload.get("reference_id", ""),
                "required_action": event.required_action,
            },
        },
    )


def find_or_create_website_lead(contact, defaults):
    organization = defaults["organization"]
    phone = contact.get("phone") or None
    email = str(contact.get("email") or "").strip()
    lead = None
    if phone:
        lead = Lead.objects.filter(organization=organization, phone=phone).first()
    if lead is None and email:
        email_matches = Lead.objects.filter(
            organization=organization, email__iexact=email
        )
        if phone:
            email_matches = email_matches.filter(phone__isnull=True)
        lead = email_matches.order_by("-created_at").first()

    if lead is None:
        if not phone:
            return Lead.objects.create(phone=None, **defaults)
        lead, created = Lead.objects.get_or_create(
            organization=organization, phone=phone, defaults=defaults
        )
        if created:
            return lead

    # Preserve the original acquisition source and curated CRM values. The
    # website event is retained separately and only fills blank profile fields.
    update_fields = []
    if phone and not lead.phone:
        lead.phone = phone
        update_fields.append("phone")
    for field, value in defaults.items():
        if field in {"source", "organization"} or not value or getattr(lead, field):
            continue
        setattr(lead, field, value)
        update_fields.append(field)
    if update_fields:
        lead.save(update_fields=[*update_fields, "updated_at"])
    return lead


class WebsiteContactSerializer(serializers.Serializer):
    name = serializers.CharField(required=False, allow_blank=True, max_length=255, default="")
    email = serializers.EmailField(required=False, allow_blank=True, default="")
    phone = serializers.CharField(required=False, allow_blank=True, max_length=30, default="")
    address = serializers.CharField(required=False, allow_blank=True, max_length=500, default="")
    city = serializers.CharField(required=False, allow_blank=True, max_length=255, default="")
    state = serializers.CharField(required=False, allow_blank=True, max_length=255, default="")
    country = serializers.CharField(required=False, allow_blank=True, max_length=255, default="")

    def validate_phone(self, value):
        return normalize_indian_phone(value) if value else ""


class WebsiteWhatsAppConsentSerializer(serializers.Serializer):
    opted_in = serializers.BooleanField()
    source = serializers.CharField(max_length=100)
    captured_at = serializers.DateTimeField()


class WebsiteEventInputSerializer(serializers.Serializer):
    schema_version = serializers.CharField(max_length=20)
    source = serializers.CharField(max_length=100)
    source_url = serializers.URLField(max_length=500)
    contact = WebsiteContactSerializer()
    whatsapp_consent = WebsiteWhatsAppConsentSerializer(required=False)
    details = serializers.JSONField(required=False, default=dict)
    event_id = serializers.CharField(max_length=128)
    event_type = serializers.ChoiceField(choices=WebsiteLeadEvent.EventType.choices)
    reference_id = serializers.CharField(required=False, allow_blank=True, max_length=255, default="")
    occurred_at = serializers.DateTimeField()

    def validate_details(self, value):
        if not isinstance(value, dict):
            raise serializers.ValidationError("details must be a JSON object.")
        return value

    def validate_source_url(self, value):
        parsed = urlparse(value)
        hostname = (parsed.hostname or "").lower()
        allowed_hosts = {
            host.strip().lower()
            for host in self.context.get("allowed_hosts", [])
            if host.strip()
        }
        is_allowed = any(hostname == host or hostname.endswith(f".{host}") for host in allowed_hosts)
        if parsed.scheme not in {"https", "http" if settings.DEBUG else "https"} or not is_allowed:
            raise serializers.ValidationError("source_url host is not allowed for this workspace.")
        return value

    def validate(self, attrs):
        attrs = super().validate(attrs)
        if contains_forbidden_key(attrs.get("details")):
            raise serializers.ValidationError(
                {"details": "Do not send credentials, OTPs, tokens, or payment-card data."}
            )
        if attrs["event_type"].endswith(("_payment_confirmed", "_purchase_confirmed")) and not str(
            (attrs.get("details") or {}).get("payment_id") or ""
        ).strip():
            raise serializers.ValidationError(
                {"details": "Confirmed payment/purchase events require details.payment_id."}
            )
        return attrs


class WebsiteLeadEventSerializer(serializers.ModelSerializer):
    notification_status = serializers.SerializerMethodField()
    notification_error = serializers.SerializerMethodField()
    event_type_display = serializers.CharField(
        source="get_event_type_display", read_only=True
    )

    class Meta:
        model = WebsiteLeadEvent
        fields = [
            "id", "event_id", "event_type", "event_type_display", "lead", "name", "phone", "email",
            "payload", "required_action", "action_status", "actioned_by", "actioned_at",
            "received_at", "notification_status", "notification_error",
        ]
        read_only_fields = fields

    def get_notification_status(self, obj):
        notification = getattr(obj, "notification", None)
        return notification.status if notification else "pending"

    def get_notification_error(self, obj):
        notification = getattr(obj, "notification", None)
        return notification.error_reason if notification else ""


class WebsiteLeadEventIngestView(APIView):
    authentication_classes = []
    permission_classes = []

    def post(self, request, workspace_slug=None):
        from core.crypto import decrypt_dict
        from core.models import IntegrationConnection, Organization

        organization = Organization.objects.filter(slug=workspace_slug).first()
        if not organization:
            return Response({"detail": "Unknown workspace."}, status=404)
        connection = IntegrationConnection.objects.filter(
            organization=organization,
            provider=IntegrationConnection.Provider.WEBSITE_LEADS,
            is_enabled=True,
        ).first()
        if not connection:
            return Response({"detail": "Website integration is not configured."}, status=503)
        try:
            secret = decrypt_dict(connection.encrypted_secrets).get("shared_secret", "")
        except ValueError:
            return Response({"detail": "Website integration credentials are unavailable."}, status=503)
        try:
            declared_size = int(request.META.get("CONTENT_LENGTH") or 0)
        except ValueError:
            declared_size = MAX_EVENT_BYTES + 1
        if declared_size > MAX_EVENT_BYTES:
            return Response({"detail": "Request is too large."}, status=413)
        body = request.body
        if len(body) > MAX_EVENT_BYTES:
            return Response({"detail": "Request is too large."}, status=413)
        if not secret:
            return Response({"detail": "Website integration is not configured."}, status=503)
        event_id = request.headers.get("X-Nexora-Event-ID", "")
        timestamp = request.headers.get("X-Nexora-Timestamp", "")
        signature_header = request.headers.get("X-Nexora-Signature", "")
        supplied = signature_header.removeprefix("v1=") if signature_header.startswith("v1=") else ""
        if not EVENT_ID_PATTERN.fullmatch(event_id):
            return Response({"detail": "Invalid event ID."}, status=400)
        try:
            request_time = int(timestamp)
        except (TypeError, ValueError):
            return Response({"detail": "Invalid timestamp."}, status=401)
        if abs(int(time.time()) - request_time) > MAX_CLOCK_SKEW_SECONDS:
            return Response({"detail": "Expired event timestamp."}, status=401)
        signed = timestamp.encode() + b"." + event_id.encode() + b"." + body
        expected = hmac.new(secret.encode(), signed, hashlib.sha256).hexdigest()
        if not hmac.compare_digest(supplied, expected):
            return Response({"detail": "Invalid event signature."}, status=401)
        try:
            payload = json.loads(body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            return Response({"detail": "Body must be valid JSON."}, status=400)
        if not isinstance(payload, dict):
            return Response({"detail": "Body must be a JSON object."}, status=400)
        digest = hashlib.sha256(body).hexdigest()
        existing = WebsiteLeadEvent.objects.filter(
            organization=organization, event_id=event_id
        ).first()
        if existing:
            if existing.payload_sha256 != digest:
                return Response({"detail": "Event ID was already used for another payload."}, status=409)
            from .tasks import send_website_event_alert

            transaction.on_commit(
                lambda: send_website_event_alert.delay(existing.id), robust=True
            )
            return Response(
                {"status": "duplicate", "event_id": event_id}, status=status.HTTP_200_OK
            )

        serializer = WebsiteEventInputSerializer(
            data=payload,
            context={"allowed_hosts": connection.configuration.get("allowed_hosts", [])},
        )
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        if data["event_id"] != event_id:
            return Response({"detail": "Body event_id does not match the signed header."}, status=400)
        contact = data["contact"]
        details = data.get("details") or {}
        required_action = required_action_for(data["event_type"], details)
        defaults = {
            "organization": organization,
            "name": contact.get("name") or contact.get("email") or "Website lead",
            "source": Lead.Source.WEBSITE,
        }
        consent = data.get("whatsapp_consent") or {}
        if consent.get("opted_in") and contact.get("phone"):
            defaults.update(
                {
                    "whatsapp_opt_in": True,
                    "whatsapp_opted_in_at": consent["captured_at"],
                    "whatsapp_opt_in_source": consent["source"],
                }
            )
        for field in ("email", "city"):
            if contact.get(field):
                defaults[field] = contact[field]
        if details.get("course") or details.get("course_name"):
            defaults["course"] = str(details.get("course") or details.get("course_name"))[:255]
        try:
            with transaction.atomic():
                lead = find_or_create_website_lead(contact, defaults)
                event = WebsiteLeadEvent.objects.create(
                    organization=organization,
                    event_id=event_id,
                    event_type=data["event_type"],
                    lead=lead,
                    name=contact.get("name", ""),
                    phone=contact.get("phone", ""),
                    email=contact.get("email", ""),
                    payload=payload,
                    payload_sha256=digest,
                    required_action=required_action,
                )
                attach_website_event_activity(event)
                from .tasks import send_website_event_alert
                from .services.automation import enqueue_automation_rules

                transaction.on_commit(
                    lambda: send_website_event_alert.delay(event.id), robust=True
                )
                transaction.on_commit(
                    lambda: enqueue_automation_rules(
                        trigger="website_lead_captured",
                        lead_id=lead.id,
                        event_key=f"website-event:{event.event_id}",
                        context={
                            "event_id": event.event_id,
                            "event_type": event.event_type,
                        },
                    ),
                    robust=True,
                )
        except IntegrityError:
            existing = WebsiteLeadEvent.objects.filter(
                organization=organization, event_id=event_id
            ).first()
            if existing and existing.payload_sha256 == digest:
                return Response({"status": "duplicate", "event_id": event_id})
            return Response({"detail": "Event ID conflict."}, status=409)
        return Response({"status": "accepted", "event_id": event_id}, status=202)


class WebsiteLeadEventViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = WebsiteLeadEventSerializer
    permission_classes = [IsAdminOrAbove]
    filter_backends = [DjangoFilterBackend, SearchFilter]
    filterset_fields = ["event_type", "action_status", "lead"]
    search_fields = ["event_id", "name", "phone", "email"]

    def get_queryset(self):
        return WebsiteLeadEvent.objects.filter(
            organization=self.request.user.organization
        ).select_related("lead", "notification")

    @action(detail=True, methods=["patch"], url_path="action")
    def update_action(self, request, pk=None):
        event = self.get_object()
        action_status = request.data.get("action_status")
        if action_status not in WebsiteLeadEvent.ActionStatus.values:
            return Response(
                {"action_status": ["Select a valid action status."]},
                status=status.HTTP_400_BAD_REQUEST,
            )
        event.action_status = action_status
        event.actioned_by = request.user
        event.actioned_at = timezone.now()
        event.save(update_fields=["action_status", "actioned_by", "actioned_at"])
        if event.lead_id:
            Activity.objects.create(
                lead_id=event.lead_id,
                user=request.user,
                action_type=Activity.ActionType.WEBSITE_ACTION_UPDATED,
                description=(
                    f"Website action marked {event.get_action_status_display().lower()}: "
                    f"{event.required_action}"
                ),
                metadata={
                    "event_id": event.event_id,
                    "event_type": event.event_type,
                    "action_status": event.action_status,
                    "required_action": event.required_action,
                },
            )
        return Response(self.get_serializer(event).data)
