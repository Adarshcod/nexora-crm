from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.utils.text import slugify
from rest_framework import serializers

from .crypto import encrypt_dict
from .models import AuditLog, BackupRecord, DataExport, IntegrationConnection, Organization, Plan, Subscription
from .usage import usage_snapshot

User = get_user_model()


class PlanSerializer(serializers.ModelSerializer):
    class Meta:
        model = Plan
        exclude = ["stripe_price_id"]


class OrganizationSerializer(serializers.ModelSerializer):
    plan = PlanSerializer(read_only=True)
    usage = serializers.SerializerMethodField()

    class Meta:
        model = Organization
        fields = ["id", "name", "slug", "status", "plan", "trial_ends_at", "onboarding_completed", "legal_name", "support_email", "brand_name", "primary_color", "logo_url", "custom_domain", "usage", "created_at", "updated_at"]
        read_only_fields = ["id", "slug", "status", "plan", "trial_ends_at", "usage", "created_at", "updated_at"]

    def get_usage(self, obj):
        return usage_snapshot(obj)

    def validate_primary_color(self, value):
        import re
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", value):
            raise serializers.ValidationError("Use a six-digit hex color.")
        return value.lower()


class OnboardingSerializer(serializers.Serializer):
    company_name = serializers.CharField(max_length=255)
    first_name = serializers.CharField(max_length=150)
    last_name = serializers.CharField(max_length=150)
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)
    accept_terms = serializers.BooleanField()
    accept_privacy = serializers.BooleanField()

    def validate_email(self, value):
        value = value.lower().strip()
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return value

    def validate_password(self, value):
        validate_password(value)
        return value

    def validate(self, attrs):
        if not attrs["accept_terms"] or not attrs["accept_privacy"]:
            raise serializers.ValidationError("Terms and privacy policy acceptance is required.")
        return attrs


class AuditLogSerializer(serializers.ModelSerializer):
    actor_email = serializers.EmailField(source="actor.email", read_only=True)
    class Meta:
        model = AuditLog
        fields = ["id", "actor", "actor_email", "action", "method", "path", "entity_type", "entity_id", "metadata", "ip_address", "request_id", "created_at"]
        read_only_fields = fields


class AsyncJobSerializer(serializers.ModelSerializer):
    download_url = serializers.SerializerMethodField()
    class Meta:
        fields = ["id", "status", "checksum", "size_bytes", "error", "created_at", "completed_at", "expires_at", "download_url"]
        read_only_fields = fields
    def get_download_url(self, obj):
        return f"{self.context['request'].path}{obj.pk}/download/" if obj.file and obj.status == obj.Status.DONE else ""


class DataExportSerializer(AsyncJobSerializer):
    class Meta(AsyncJobSerializer.Meta):
        model = DataExport


class BackupSerializer(AsyncJobSerializer):
    class Meta(AsyncJobSerializer.Meta):
        model = BackupRecord
        fields = AsyncJobSerializer.Meta.fields + ["kind", "restored_at"]


class IntegrationConnectionSerializer(serializers.ModelSerializer):
    secrets = serializers.DictField(write_only=True, required=False)
    secrets_configured = serializers.SerializerMethodField()
    class Meta:
        model = IntegrationConnection
        fields = ["id", "provider", "is_enabled", "configuration", "secrets", "secrets_configured", "last_tested_at", "last_error", "updated_at"]
        read_only_fields = ["id", "secrets_configured", "last_tested_at", "last_error", "updated_at"]
    def get_secrets_configured(self, obj):
        return bool(obj.encrypted_secrets)
    def create(self, validated_data):
        secrets = validated_data.pop("secrets", None)
        if secrets is not None:
            validated_data["encrypted_secrets"] = encrypt_dict(secrets)
        return super().create(validated_data)
    def update(self, instance, validated_data):
        secrets = validated_data.pop("secrets", None)
        if secrets is not None:
            validated_data["encrypted_secrets"] = encrypt_dict(secrets)
        return super().update(instance, validated_data)
