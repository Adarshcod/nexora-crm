import re

from django.contrib.auth import get_user_model
from rest_framework import serializers

from campaigns.models import MessageLog, WebsiteLeadEvent

from .models import (
    Activity,
    CustomField,
    CustomFieldValue,
    DataImport,
    Lead,
    Note,
    Reminder,
)

User = get_user_model()


class MessageLogBriefSerializer(serializers.ModelSerializer):
    class Meta:
        model = MessageLog
        fields = [
            "id",
            "campaign",
            "wa_message_id",
            "status",
            "error_reason",
            "sent_at",
            "delivered_at",
            "read_at",
        ]
        read_only_fields = fields


class WebsiteLeadEventBriefSerializer(serializers.ModelSerializer):
    event_type_display = serializers.CharField(
        source="get_event_type_display", read_only=True
    )

    class Meta:
        model = WebsiteLeadEvent
        fields = [
            "id",
            "event_id",
            "event_type",
            "event_type_display",
            "name",
            "phone",
            "email",
            "payload",
            "required_action",
            "action_status",
            "actioned_by",
            "actioned_at",
            "received_at",
        ]
        read_only_fields = fields


# ---------- Note ----------
class NoteSerializer(serializers.ModelSerializer):
    created_by_name = serializers.SerializerMethodField()

    class Meta:
        model = Note
        fields = ["id", "lead", "text", "created_by", "created_by_name", "created_at"]
        read_only_fields = ["id", "lead", "created_by", "created_at"]

    def get_created_by_name(self, obj):
        if obj.created_by:
            return f"{obj.created_by.first_name} {obj.created_by.last_name}".strip() or obj.created_by.email
        return None


# ---------- Reminder ----------
class ReminderSerializer(serializers.ModelSerializer):
    assigned_to_name = serializers.SerializerMethodField()
    created_by_name = serializers.SerializerMethodField()

    class Meta:
        model = Reminder
        fields = [
            "id",
            "lead",
            "assigned_to",
            "assigned_to_name",
            "note",
            "reminder_at",
            "status",
            "notified",
            "created_by",
            "created_by_name",
            "completed_at",
            "created_at",
        ]
        read_only_fields = ["id", "lead", "created_by", "notified", "completed_at", "created_at"]

    def get_assigned_to_name(self, obj):
        if obj.assigned_to:
            return f"{obj.assigned_to.first_name} {obj.assigned_to.last_name}".strip() or obj.assigned_to.email
        return None

    def get_created_by_name(self, obj):
        if obj.created_by:
            return f"{obj.created_by.first_name} {obj.created_by.last_name}".strip() or obj.created_by.email
        return None


# ---------- Activity ----------
class ActivitySerializer(serializers.ModelSerializer):
    user_name = serializers.SerializerMethodField()

    class Meta:
        model = Activity
        fields = [
            "id",
            "lead",
            "user",
            "user_name",
            "action_type",
            "description",
            "metadata",
            "created_at",
        ]
        read_only_fields = fields

    def get_user_name(self, obj):
        if obj.user:
            return f"{obj.user.first_name} {obj.user.last_name}".strip() or obj.user.email
        if obj.action_type == Activity.ActionType.WEBSITE_ACTIVITY:
            return "Website integration"
        return None


# ---------- Custom Fields ----------
class CustomFieldSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomField
        fields = [
            "id",
            "label",
            "field_type",
            "placeholder",
            "required",
            "options",
            "default_value",
            "order",
            "is_active",
            "created_by",
            "created_at",
        ]
        read_only_fields = ["id", "created_by", "created_at"]


class CustomFieldValueSerializer(serializers.ModelSerializer):
    field_label = serializers.CharField(source="field.label", read_only=True)
    field_type = serializers.CharField(source="field.field_type", read_only=True)

    class Meta:
        model = CustomFieldValue
        fields = ["id", "lead", "field", "field_label", "field_type", "value"]
        read_only_fields = ["id"]


class CustomFieldValueWriteSerializer(serializers.Serializer):
    """Accepts {field_id: value, ...} dict for bulk upsert on a lead."""
    values = serializers.DictField(child=serializers.CharField(allow_blank=True))


# ---------- Lead ----------
class LeadSerializer(serializers.ModelSerializer):
    assigned_to_name = serializers.SerializerMethodField()
    last_contacted_at = serializers.SerializerMethodField()
    custom_fields = serializers.DictField(
        child=serializers.CharField(allow_blank=True),
        write_only=True,
        required=False,
    )
    website_event_count = serializers.IntegerField(read_only=True, default=0)
    pending_website_actions = serializers.IntegerField(read_only=True, default=0)
    latest_website_activity_at = serializers.DateTimeField(
        read_only=True, allow_null=True, default=None
    )
    latest_website_event_type = serializers.CharField(
        read_only=True, allow_null=True, default=None
    )
    website_required_action = serializers.CharField(
        read_only=True, allow_null=True, default=None
    )

    class Meta:
        model = Lead
        fields = [
            "id",
            "name",
            "phone",
            "email",
            "course",
            "city",
            "status",
            "source",
            "notes",
            "whatsapp_opt_in",
            "whatsapp_opted_in_at",
            "whatsapp_opt_in_source",
            "contact_status",
            "contacted_at",
            "assigned_to",
            "assigned_to_name",
            "last_contacted_at",
            "website_event_count",
            "pending_website_actions",
            "latest_website_activity_at",
            "latest_website_event_type",
            "website_required_action",
            "custom_fields",
            "created_by",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "contacted_at",
            "whatsapp_opted_in_at",
            "created_by",
            "created_at",
            "updated_at",
            "source",
        ]

    def get_assigned_to_name(self, obj):
        if obj.assigned_to:
            return f"{obj.assigned_to.first_name} {obj.assigned_to.last_name}".strip() or obj.assigned_to.email
        return None

    def get_last_contacted_at(self, obj):
        message_contact = getattr(obj, "last_message_contacted_at", None)
        dates = [value for value in (obj.contacted_at, message_contact) if value]
        return max(dates) if dates else None

    def validate_phone(self, value):
        digits = re.sub(r"\D", "", value or "")
        if not digits and self.instance is not None and not self.instance.phone:
            return None
        if len(digits) == 10:
            return f"+91{digits}"
        if len(digits) == 12 and digits.startswith("91"):
            return f"+{digits}"
        raise serializers.ValidationError(
            "Enter a valid 10-digit Indian mobile number."
        )

    def _save_custom_fields(self, lead, values):
        if not values:
            return

        field_ids = []
        for field_id in values:
            try:
                field_ids.append(int(field_id))
            except (TypeError, ValueError):
                raise serializers.ValidationError(
                    {"custom_fields": f"Invalid custom field id: {field_id}"}
                )

        active_fields = {
            str(field.id): field
            for field in CustomField.objects.filter(
                id__in=field_ids,
                organization=self.context["request"].user.organization,
                is_active=True,
            )
        }
        for field_id, value in values.items():
            field = active_fields.get(str(field_id))
            if field:
                CustomFieldValue.objects.update_or_create(
                    lead=lead,
                    field=field,
                    defaults={"value": value},
                )

    def validate(self, attrs):
        attrs = super().validate(attrs)
        request = self.context.get("request")
        if self.instance is None and not str(attrs.get("phone") or "").strip():
            raise serializers.ValidationError(
                {"phone": "Phone number is required when adding a lead manually."}
            )
        if "whatsapp_opt_in" in attrs and request and not request.user.is_admin_or_above:
            raise serializers.ValidationError(
                {"whatsapp_opt_in": "Only an admin can change WhatsApp consent."}
            )
        effective_phone = attrs.get(
            "phone", self.instance.phone if self.instance is not None else None
        )
        if attrs.get("whatsapp_opt_in") and not effective_phone:
            raise serializers.ValidationError(
                {"whatsapp_opt_in": "A phone number is required for WhatsApp consent."}
            )
        phone = attrs.get("phone")
        if phone:
            duplicate = Lead.objects.filter(
                phone=phone, organization=request.user.organization
            )
            if self.instance:
                duplicate = duplicate.exclude(pk=self.instance.pk)
            if duplicate.exists():
                raise serializers.ValidationError(
                    {"phone": "A lead with this phone number already exists."}
                )

        values = attrs.get("custom_fields", {})
        try:
            field_ids = {int(field_id) for field_id in values}
        except (TypeError, ValueError):
            raise serializers.ValidationError(
                {"custom_fields": "Custom field ids must be integers."}
            )
        active_ids = set(
            CustomField.objects.filter(
                id__in=field_ids,
                organization=request.user.organization,
                is_active=True,
            ).values_list(
                "id", flat=True
            )
        )
        if field_ids != active_ids:
            raise serializers.ValidationError(
                {"custom_fields": "One or more custom fields are invalid or inactive."}
            )

        if self.instance is not None:
            return attrs

        missing = []
        for field in CustomField.objects.filter(
            organization=request.user.organization, is_active=True, required=True
        ):
            value = values.get(str(field.id), "")
            if not str(value).strip() or (
                field.field_type == CustomField.FieldType.CHECKBOX
                and str(value).lower() != "true"
            ):
                missing.append(field.label)
        if missing:
            raise serializers.ValidationError(
                {"custom_fields": f"Required fields missing: {', '.join(missing)}"}
            )
        return attrs

    def create(self, validated_data):
        custom_fields = validated_data.pop("custom_fields", {})
        lead = super().create(validated_data)
        self._save_custom_fields(lead, custom_fields)
        return lead

    def update(self, instance, validated_data):
        custom_fields = validated_data.pop("custom_fields", None)
        lead = super().update(instance, validated_data)
        if custom_fields is not None:
            self._save_custom_fields(lead, custom_fields)
        return lead


class LeadDetailSerializer(serializers.ModelSerializer):
    messages = MessageLogBriefSerializer(source="message_logs", many=True, read_only=True)
    lead_notes = NoteSerializer(many=True, read_only=True)
    reminders = ReminderSerializer(many=True, read_only=True)
    activities = ActivitySerializer(many=True, read_only=True)
    custom_values = CustomFieldValueSerializer(many=True, read_only=True)
    website_events = WebsiteLeadEventBriefSerializer(many=True, read_only=True)
    assigned_to_name = serializers.SerializerMethodField()
    last_contacted_at = serializers.SerializerMethodField()
    website_event_count = serializers.IntegerField(read_only=True, default=0)
    pending_website_actions = serializers.IntegerField(read_only=True, default=0)
    latest_website_activity_at = serializers.DateTimeField(
        read_only=True, allow_null=True, default=None
    )
    latest_website_event_type = serializers.CharField(
        read_only=True, allow_null=True, default=None
    )
    website_required_action = serializers.CharField(
        read_only=True, allow_null=True, default=None
    )

    class Meta:
        model = Lead
        fields = [
            "id",
            "name",
            "phone",
            "email",
            "course",
            "city",
            "status",
            "source",
            "notes",
            "whatsapp_opt_in",
            "whatsapp_opted_in_at",
            "whatsapp_opt_in_source",
            "contact_status",
            "contacted_at",
            "assigned_to",
            "assigned_to_name",
            "last_contacted_at",
            "website_event_count",
            "pending_website_actions",
            "latest_website_activity_at",
            "latest_website_event_type",
            "website_required_action",
            "created_by",
            "created_at",
            "updated_at",
            "messages",
            "lead_notes",
            "reminders",
            "activities",
            "custom_values",
            "website_events",
        ]
        read_only_fields = [
            "id",
            "created_by",
            "created_at",
            "updated_at",
            "whatsapp_opted_in_at",
            "messages",
            "lead_notes",
            "reminders",
            "activities",
            "custom_values",
            "website_events",
        ]

    def get_assigned_to_name(self, obj):
        if obj.assigned_to:
            return f"{obj.assigned_to.first_name} {obj.assigned_to.last_name}".strip() or obj.assigned_to.email
        return None

    def get_last_contacted_at(self, obj):
        message_contact = getattr(obj, "last_message_contacted_at", None)
        dates = [value for value in (obj.contacted_at, message_contact) if value]
        return max(dates) if dates else None


class DataImportSerializer(serializers.ModelSerializer):
    class Meta:
        model = DataImport
        fields = [
            "id",
            "file_name",
            "file",
            "total_rows",
            "imported",
            "updated",
            "skipped",
            "errors",
            "error_log",
            "status",
            "uploaded_by",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "file_name",
            "total_rows",
            "imported",
            "updated",
            "skipped",
            "errors",
            "error_log",
            "status",
            "uploaded_by",
            "created_at",
        ]
