import re
from pathlib import Path

from django.db.models import Count
from rest_framework import serializers

from leads.models import Lead

from .models import (
    Campaign,
    MessageLog,
    WAAutomationRule,
    WAAutomationRun,
    WATemplate,
    WhatsAppInboundMessage,
    WhatsAppIntegration,
)
from .media import validate_media_file

ALLOWED_VARIABLES = {"name", "phone", "email", "course", "city", "status", "source"}


def template_placeholder_count(body: str) -> int:
    positions = [int(value) for value in re.findall(r"{{\s*(\d+)\s*}}", body)]
    if not positions:
        return 0
    expected = list(range(1, max(positions) + 1))
    if sorted(set(positions)) != expected:
        raise serializers.ValidationError(
            "Template placeholders must be sequential: {{1}}, {{2}}, and so on."
        )
    return max(positions)


class WATemplateSerializer(serializers.ModelSerializer):
    class Meta:
        model = WATemplate
        fields = [
            "id",
            "name",
            "display_name",
            "meta_template_id",
            "category",
            "language",
            "status",
            "body_text",
            "header_type",
            "footer_text",
            "variables",
            "variable_examples",
            "rejection_reason",
            "is_active",
            "created_by",
            "created_at",
            "updated_at",
            "synced_at",
        ]
        read_only_fields = [
            "id",
            "meta_template_id",
            "status",
            "rejection_reason",
            "created_by",
            "created_at",
            "updated_at",
            "synced_at",
        ]

    def validate_name(self, value):
        value = value.strip().lower().replace(" ", "_")
        if not re.fullmatch(r"[a-z0-9_]+", value):
            raise serializers.ValidationError("Use lowercase letters, numbers, and underscores only.")
        return value

    def validate(self, attrs):
        attrs = super().validate(attrs)
        category = attrs.get("category", getattr(self.instance, "category", ""))
        if self.instance is None and category == WATemplate.Category.AUTHENTICATION:
            raise serializers.ValidationError(
                {"category": "Authentication templates use Meta-managed formats; create them in Meta and sync them here."}
            )
        body = attrs.get("body_text", getattr(self.instance, "body_text", ""))
        variables = attrs.get("variables", getattr(self.instance, "variables", []))
        examples = attrs.get(
            "variable_examples", getattr(self.instance, "variable_examples", [])
        )
        count = template_placeholder_count(body)
        if len(variables) != count:
            raise serializers.ValidationError(
                {"variables": f"Provide one lead field mapping for each of the {count} placeholders."}
            )
        invalid = sorted(set(variables) - ALLOWED_VARIABLES)
        if invalid:
            raise serializers.ValidationError(
                {"variables": f"Unsupported lead fields: {', '.join(invalid)}"}
            )
        if count and len(examples) != count:
            raise serializers.ValidationError(
                {"variable_examples": f"Provide {count} example values for Meta review."}
            )
        return attrs


class CampaignSerializer(serializers.ModelSerializer):
    lead_count = serializers.SerializerMethodField()
    template_name = serializers.CharField(source="template.display_name", read_only=True)
    template_status = serializers.CharField(source="template.status", read_only=True)
    delivery_stats = serializers.SerializerMethodField()

    class Meta:
        model = Campaign
        fields = [
            "id",
            "name",
            "campaign_type",
            "template",
            "template_name",
            "template_status",
            "leads",
            "audience_filters",
            "media_file",
            "media_type",
            "media_original_name",
            "lead_count",
            "delivery_stats",
            "status",
            "scheduled_at",
            "created_by",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "lead_count",
            "delivery_stats",
            "status",
            "created_by",
            "created_at",
            "media_type",
            "media_original_name",
        ]
        extra_kwargs = {
            "leads": {"required": False},
            "media_file": {"write_only": True},
        }

    def validate_template(self, value):
        request = self.context.get("request")
        if request and value.organization_id != request.user.organization_id:
            raise serializers.ValidationError(
                "Template does not belong to this workspace."
            )
        if value.status != WATemplate.Status.APPROVED or not value.is_active:
            raise serializers.ValidationError("Select an active Meta-approved template.")
        placeholder_count = template_placeholder_count(value.body_text)
        if len(value.variables) != placeholder_count or any(
            not field for field in value.variables
        ):
            raise serializers.ValidationError(
                "Complete the lead-field mapping for every template placeholder first."
            )
        return value

    def validate_leads(self, value):
        request = self.context.get("request")
        if request and any(
            lead.organization_id != request.user.organization_id for lead in value
        ):
            raise serializers.ValidationError(
                "Every selected lead must belong to this workspace."
            )
        invalid = [lead.id for lead in value if not lead.whatsapp_opt_in]
        if invalid:
            raise serializers.ValidationError(
                "Every selected lead must have recorded WhatsApp consent."
            )
        return value

    def validate(self, attrs):
        attrs = super().validate(attrs)
        template = attrs.get("template", getattr(self.instance, "template", None))
        upload = attrs.get("media_file")
        if not template:
            return attrs
        if template.header_type == WATemplate.HeaderType.NONE:
            if upload:
                raise serializers.ValidationError(
                    {"media_file": "Select a Meta-approved template with a media header."}
                )
            attrs["media_type"] = ""
            attrs["media_original_name"] = ""
        else:
            if not upload and not getattr(self.instance, "media_file", None):
                raise serializers.ValidationError(
                    {"media_file": f"Attach a {template.header_type.lower()} for this template."}
                )
            if upload:
                validate_media_file(upload, template.header_type)
                attrs["media_type"] = template.header_type
                attrs["media_original_name"] = Path(upload.name).name[:255]
        return attrs

    def get_lead_count(self, obj):
        return obj.leads.count()

    def get_delivery_stats(self, obj):
        stats = {choice: 0 for choice, _ in MessageLog.Status.choices}
        for row in obj.message_logs.values("status").annotate(total=Count("id")):
            stats[row["status"]] = row["total"]
        stats["total"] = sum(stats.values())
        return stats


class CampaignDetailSerializer(CampaignSerializer):
    pass


class MessageLogSerializer(serializers.ModelSerializer):
    lead_name = serializers.CharField(source="lead.name", read_only=True)

    class Meta:
        model = MessageLog
        fields = [
            "id",
            "campaign",
            "lead",
            "lead_name",
            "recipient_phone",
            "wa_message_id",
            "status",
            "error_reason",
            "provider_error_code",
            "attempts",
            "created_at",
            "last_attempt_at",
            "sent_at",
            "delivered_at",
            "read_at",
        ]
        read_only_fields = fields


class MessageStatusUpdateSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=MessageLog.Status.choices)
    log_id = serializers.IntegerField(required=False, allow_null=True)


class WhatsAppIntegrationSerializer(serializers.ModelSerializer):
    credentials = serializers.DictField(write_only=True, required=False)
    credentials_configured = serializers.SerializerMethodField()

    class Meta:
        model = WhatsAppIntegration
        fields = [
            "is_enabled",
            "website_alerts_enabled",
            "website_alert_phone",
            "website_alert_template",
            "daily_limit",
            "messages_per_second",
            "graph_api_version",
            "credentials",
            "credentials_configured",
            "updated_at",
        ]
        read_only_fields = ["credentials_configured", "updated_at"]

    def get_credentials_configured(self, obj):
        return bool(obj.encrypted_credentials)

    def update(self, instance, validated_data):
        from core.crypto import encrypt_dict

        credentials = validated_data.pop("credentials", None)
        if credentials is not None:
            required = {"access_token", "app_secret", "app_id", "waba_id", "phone_number_id", "webhook_verify_token"}
            missing = sorted(required - {key for key, value in credentials.items() if str(value).strip()})
            if missing:
                raise serializers.ValidationError({"credentials": f"Missing: {', '.join(missing)}"})
            validated_data["encrypted_credentials"] = encrypt_dict(credentials)
        return super().update(instance, validated_data)

    def validate_daily_limit(self, value):
        if not 1 <= value <= 1000:
            raise serializers.ValidationError("Daily limit must be between 1 and 1000.")
        return value

    def validate_messages_per_second(self, value):
        if not 1 <= value <= 20:
            raise serializers.ValidationError("Send rate must be between 1 and 20 messages per second.")
        return value


class WhatsAppInboundMessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = WhatsAppInboundMessage
        fields = [
            "id",
            "wa_message_id",
            "phone",
            "contact_name",
            "message_type",
            "text",
            "received_at",
        ]
        read_only_fields = fields


class WAAutomationRuleSerializer(serializers.ModelSerializer):
    template_name = serializers.CharField(source="template.display_name", read_only=True)
    run_count = serializers.IntegerField(read_only=True, default=0)
    sent_count = serializers.IntegerField(read_only=True, default=0)
    failed_count = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = WAAutomationRule
        fields = [
            "id",
            "name",
            "trigger",
            "template",
            "template_name",
            "trigger_status",
            "lead_source",
            "delay_minutes",
            "is_active",
            "run_count",
            "sent_count",
            "failed_count",
            "created_by",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "template_name",
            "run_count",
            "sent_count",
            "failed_count",
            "created_by",
            "created_at",
            "updated_at",
        ]

    def validate_template(self, value):
        request = self.context.get("request")
        if request and value.organization_id != request.user.organization_id:
            raise serializers.ValidationError("Template does not belong to this workspace.")
        if value.status != WATemplate.Status.APPROVED or not value.is_active:
            raise serializers.ValidationError("Select an active Meta-approved template.")
        if value.header_type != WATemplate.HeaderType.NONE:
            raise serializers.ValidationError(
                "Automations currently require a text-only template."
            )
        count = template_placeholder_count(value.body_text)
        if len(value.variables) != count:
            raise serializers.ValidationError(
                "Map every template placeholder to a lead field first."
            )
        return value

    def validate_delay_minutes(self, value):
        if value > 43_200:
            raise serializers.ValidationError("Delay cannot exceed 30 days.")
        return value

    def validate(self, attrs):
        attrs = super().validate(attrs)
        trigger = attrs.get("trigger", getattr(self.instance, "trigger", ""))
        trigger_status = attrs.get(
            "trigger_status", getattr(self.instance, "trigger_status", "")
        )
        if trigger == WAAutomationRule.Trigger.LEAD_STATUS_CHANGED:
            if not trigger_status:
                raise serializers.ValidationError(
                    {"trigger_status": "Choose the lead status that starts this rule."}
                )
        elif trigger_status:
            raise serializers.ValidationError(
                {"trigger_status": "Status is only valid for status-change rules."}
            )
        return attrs


class WAAutomationRunSerializer(serializers.ModelSerializer):
    rule_name = serializers.CharField(source="rule.name", read_only=True)
    lead_name = serializers.CharField(source="lead.name", read_only=True)
    phone = serializers.CharField(source="lead.phone", read_only=True)
    template_name = serializers.CharField(
        source="rule.template.display_name", read_only=True
    )
    message_status = serializers.CharField(
        source="message_log.status", read_only=True, allow_null=True
    )

    class Meta:
        model = WAAutomationRun
        fields = [
            "id",
            "rule",
            "rule_name",
            "lead",
            "lead_name",
            "phone",
            "template_name",
            "event_key",
            "trigger_context",
            "status",
            "message_status",
            "scheduled_for",
            "started_at",
            "completed_at",
            "error_reason",
            "created_at",
        ]
        read_only_fields = fields
