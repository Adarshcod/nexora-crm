import json
from datetime import timedelta

import httpx
import stripe
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.tokens import default_token_generator
from django.db import transaction
from django.http import FileResponse
from django.utils import timezone
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from django.utils.text import slugify
from rest_framework import serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsSuperAdmin, IsWorkspaceOwner

from .middleware import client_ip
from .integrations import IntegrationError, execute, test_connection
from .models import AccountDeletionRequest, AuditLog, BackupRecord, DataExport, IntegrationConnection, LegalAcceptance, Organization, Plan, Subscription
from .serializers import AuditLogSerializer, BackupSerializer, DataExportSerializer, IntegrationConnectionSerializer, OnboardingSerializer, OrganizationSerializer, PlanSerializer
from .tasks import build_backup, build_data_export, restore_backup, send_password_reset_email

User = get_user_model()


def unique_slug(name):
    base = slugify(name)[:65] or "workspace"
    candidate = base
    index = 2
    while Organization.objects.filter(slug=candidate).exists():
        candidate = f"{base}-{index}"
        index += 1
    return candidate


class PlanListView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    def get(self, request):
        return Response(PlanSerializer(Plan.objects.filter(is_active=True, is_public=True), many=True).data)


class OnboardingRegisterView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    def post(self, request):
        serializer = OnboardingSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        if not settings.TERMS_VERSION or not settings.PRIVACY_VERSION:
            return Response({"detail": "Customer onboarding is unavailable until legal document versions are configured."}, status=503)
        plan = Plan.objects.filter(is_active=True, is_public=True).order_by("monthly_price").first()
        if not plan:
            return Response({"detail": "No subscription plan is available."}, status=503)
        data = serializer.validated_data
        with transaction.atomic():
            organization = Organization.objects.create(name=data["company_name"], slug=unique_slug(data["company_name"]), plan=plan, trial_ends_at=timezone.now() + timedelta(days=14), support_email=data["email"])
            user = User.objects.create_user(email=data["email"], username=data["email"], password=data["password"], first_name=data["first_name"], last_name=data["last_name"], role=User.Role.SUPERADMIN, organization=organization)
            Subscription.objects.create(organization=organization, status="trialing")
            for document, version in (("terms", settings.TERMS_VERSION), ("privacy", settings.PRIVACY_VERSION)):
                LegalAcceptance.objects.create(organization=organization, user=user, document=document, version=version, ip_address=client_ip(request))
        return Response({"detail": "Workspace created.", "organization": OrganizationSerializer(organization, context={"request": request}).data}, status=201)


class OrganizationView(APIView):
    permission_classes = [IsAuthenticated]
    def get(self, request):
        if not request.user.organization_id:
            return Response({"detail": "No workspace is assigned."}, status=403)
        return Response(OrganizationSerializer(request.user.organization, context={"request": request}).data)
    def patch(self, request):
        if request.user.role != User.Role.SUPERADMIN:
            return Response({"detail": "Only the workspace owner can change workspace settings."}, status=403)
        serializer = OrganizationSerializer(request.user.organization, data=request.data, partial=True, context={"request": request})
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


class BillingCheckoutView(APIView):
    permission_classes = [IsWorkspaceOwner]
    def post(self, request):
        if not settings.STRIPE_SECRET_KEY or not settings.APP_PUBLIC_URL:
            return Response({"detail": "Stripe billing is not configured."}, status=503)
        try:
            plan = Plan.objects.get(pk=request.data.get("plan_id"), is_active=True, is_public=True)
        except Plan.DoesNotExist:
            return Response({"plan_id": ["Select an active plan."]}, status=400)
        if not plan.stripe_price_id:
            return Response({"detail": "This plan is not connected to a Stripe price."}, status=409)
        organization = request.user.organization
        stripe.api_key = settings.STRIPE_SECRET_KEY
        kwargs = {"mode": "subscription", "line_items": [{"price": plan.stripe_price_id, "quantity": 1}], "client_reference_id": str(organization.id), "success_url": f"{settings.APP_PUBLIC_URL}/settings/billing?checkout=success", "cancel_url": f"{settings.APP_PUBLIC_URL}/settings/billing?checkout=cancelled", "metadata": {"organization_id": str(organization.id), "plan_id": str(plan.id)}, "subscription_data": {"metadata": {"organization_id": str(organization.id), "plan_id": str(plan.id)}}}
        if organization.stripe_customer_id:
            kwargs["customer"] = organization.stripe_customer_id
        else:
            kwargs["customer_email"] = request.user.email
        session = stripe.checkout.Session.create(**kwargs)
        return Response({"url": session.url}, status=201)


class BillingPortalView(APIView):
    permission_classes = [IsWorkspaceOwner]
    def post(self, request):
        organization = request.user.organization
        if not settings.STRIPE_SECRET_KEY or not settings.APP_PUBLIC_URL or not organization.stripe_customer_id:
            return Response({"detail": "A Stripe customer is not connected."}, status=409)
        stripe.api_key = settings.STRIPE_SECRET_KEY
        session = stripe.billing_portal.Session.create(customer=organization.stripe_customer_id, return_url=f"{settings.APP_PUBLIC_URL}/settings/billing")
        return Response({"url": session.url})


class StripeWebhookView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    def post(self, request):
        if not settings.STRIPE_SECRET_KEY or not settings.STRIPE_WEBHOOK_SECRET:
            return Response({"detail": "Stripe webhook is not configured."}, status=503)
        stripe.api_key = settings.STRIPE_SECRET_KEY
        try:
            event = stripe.Webhook.construct_event(request.body, request.headers.get("Stripe-Signature", ""), settings.STRIPE_WEBHOOK_SECRET)
        except (ValueError, stripe.error.SignatureVerificationError):
            return Response({"detail": "Invalid Stripe signature."}, status=400)
        obj = event["data"]["object"]
        if event["type"] == "checkout.session.completed":
            metadata = obj.get("metadata") or {}
            organization = Organization.objects.filter(pk=metadata.get("organization_id")).first()
            if organization:
                organization.stripe_customer_id = str(obj.get("customer") or "")
                organization.status = Organization.Status.ACTIVE
                plan = Plan.objects.filter(pk=metadata.get("plan_id")).first()
                if plan:
                    organization.plan = plan
                organization.save()
                Subscription.objects.update_or_create(organization=organization, defaults={"stripe_subscription_id": str(obj.get("subscription") or ""), "status": "active"})
        elif event["type"].startswith("customer.subscription."):
            organization = Organization.objects.filter(stripe_customer_id=str(obj.get("customer") or "")).first()
            if organization:
                sub, _ = Subscription.objects.get_or_create(organization=organization)
                sub.stripe_subscription_id = str(obj.get("id") or "")
                sub.status = str(obj.get("status") or "")
                sub.cancel_at_period_end = bool(obj.get("cancel_at_period_end"))
                period_end = obj.get("current_period_end")
                sub.current_period_end = timezone.datetime.fromtimestamp(period_end, tz=timezone.utc) if period_end else None
                sub.save()
                organization.status = Organization.Status.ACTIVE if sub.status in {"active", "trialing"} else Organization.Status.PAST_DUE if sub.status in {"past_due", "unpaid"} else Organization.Status.SUSPENDED
                organization.save(update_fields=["status", "updated_at"])
        return Response({"received": True})


class PasswordResetRequestView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    def post(self, request):
        email = str(request.data.get("email") or "").lower().strip()
        user = User.objects.filter(email__iexact=email, is_active=True).first()
        if user and settings.APP_PUBLIC_URL:
            uid = urlsafe_base64_encode(force_bytes(user.pk))
            token = default_token_generator.make_token(user)
            transaction.on_commit(lambda: send_password_reset_email.delay(user.id, f"{settings.APP_PUBLIC_URL}/reset-password/{uid}/{token}"), robust=True)
        return Response({"detail": "If the account exists, a reset link will be sent."}, status=202)


class PasswordResetConfirmView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    def post(self, request):
        try:
            user = User.objects.get(pk=force_str(urlsafe_base64_decode(request.data.get("uid", ""))))
        except (User.DoesNotExist, ValueError, TypeError, OverflowError):
            return Response({"detail": "The reset link is invalid or expired."}, status=400)
        token = request.data.get("token", "")
        if not default_token_generator.check_token(user, token):
            return Response({"detail": "The reset link is invalid or expired."}, status=400)
        password = str(request.data.get("password") or "")
        try:
            validate_password(password, user)
        except Exception as exc:
            return Response({"password": list(exc.messages)}, status=400)
        user.set_password(password)
        user.save(update_fields=["password"])
        return Response({"detail": "Password reset successfully."})


class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = AuditLogSerializer
    permission_classes = [IsSuperAdmin]
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["actor__email", "action", "path", "entity_type", "entity_id"]
    ordering_fields = ["created_at", "action"]
    def get_queryset(self):
        return AuditLog.objects.filter(organization=self.request.user.organization).select_related("actor")


class TenantJobViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [IsSuperAdmin]
    task = None
    def get_queryset(self):
        return self.queryset.model.objects.filter(organization=self.request.user.organization)
    def create(self, request, *args, **kwargs):
        job = self.queryset.model.objects.create(organization=request.user.organization, requested_by=request.user)
        transaction.on_commit(lambda: self.task.delay(job.id), robust=True)
        return Response(self.get_serializer(job).data, status=202)
    @action(detail=True, methods=["get"])
    def download(self, request, pk=None):
        job = self.get_object()
        if not job.file or job.status != job.Status.DONE or (job.expires_at and job.expires_at < timezone.now()):
            return Response({"detail": "File is unavailable or expired."}, status=410)
        return FileResponse(job.file.open("rb"), as_attachment=True, filename=job.file.name.rsplit("/", 1)[-1])


class DataExportViewSet(TenantJobViewSet):
    queryset = DataExport.objects.all()
    serializer_class = DataExportSerializer
    task = build_data_export


class BackupViewSet(TenantJobViewSet):
    queryset = BackupRecord.objects.all()
    serializer_class = BackupSerializer
    task = build_backup

    @action(detail=True, methods=["post"])
    def restore(self, request, pk=None):
        job = self.get_object()
        if job.status != job.Status.DONE or not job.file:
            return Response(
                {"detail": "Only a completed backup can be restored."}, status=409
            )
        transaction.on_commit(lambda: restore_backup.delay(job.id), robust=True)
        return Response(
            {
                "detail": "Verified merge restore queued. Automations are restored disabled and message history is not replayed.",
                "backup_id": job.id,
            },
            status=202,
        )


class AccountDeletionView(APIView):
    permission_classes = [IsSuperAdmin]
    def get(self, request):
        item = AccountDeletionRequest.objects.filter(organization=request.user.organization).first()
        return Response({"status": item.status, "scheduled_for": item.scheduled_for} if item else {"status": "none"})
    def post(self, request):
        organization = request.user.organization
        confirmation = str(request.data.get("confirmation") or "")
        if confirmation != organization.name:
            return Response({"confirmation": ["Enter the exact company name."]}, status=400)
        item, _ = AccountDeletionRequest.objects.update_or_create(organization=organization, defaults={"requested_by": request.user, "status": "pending", "scheduled_for": timezone.now() + timedelta(days=14), "confirmation_text": confirmation})
        organization.status = Organization.Status.CANCELLATION_PENDING
        organization.save(update_fields=["status", "updated_at"])
        return Response({"status": item.status, "scheduled_for": item.scheduled_for}, status=202)
    def delete(self, request):
        item = AccountDeletionRequest.objects.filter(organization=request.user.organization, status="pending").first()
        if item:
            item.status = "cancelled"
            item.save(update_fields=["status"])
            request.user.organization.status = Organization.Status.ACTIVE
            request.user.organization.save(update_fields=["status", "updated_at"])
        return Response(status=204)


class IntegrationConnectionViewSet(viewsets.ModelViewSet):
    serializer_class = IntegrationConnectionSerializer
    permission_classes = [IsSuperAdmin]
    def get_queryset(self):
        return IntegrationConnection.objects.filter(organization=self.request.user.organization)
    def perform_create(self, serializer):
        serializer.save(organization=self.request.user.organization)
    @action(detail=True, methods=["post"])
    def test(self, request, pk=None):
        connection = self.get_object()
        if not connection.encrypted_secrets:
            return Response({"detail": "Provider credentials are not configured."}, status=409)
        try:
            provider_response = test_connection(connection)
        except (IntegrationError, Exception) as exc:
            message = str(exc) if isinstance(exc, IntegrationError) else "Provider connection failed."
            connection.last_tested_at = timezone.now()
            connection.last_error = message[:1000]
            connection.save(update_fields=["last_tested_at", "last_error", "updated_at"])
            code = exc.status_code if isinstance(exc, IntegrationError) else 502
            return Response({"connected": False, "detail": message}, status=code)
        connection.last_tested_at = timezone.now()
        connection.last_error = ""
        connection.save(update_fields=["last_tested_at", "last_error", "updated_at"])
        return Response({"connected": True, "provider": connection.provider, "provider_response": provider_response})

    @action(detail=True, methods=["post"])
    def execute(self, request, pk=None):
        connection = self.get_object()
        try:
            result = execute(connection, request.data)
        except IntegrationError as exc:
            return Response({"detail": str(exc)}, status=exc.status_code)
        except httpx.RequestError:
            return Response({"detail": "Provider is temporarily unavailable."}, status=502)
        return Response({"accepted": True, "provider": connection.provider, "result": result}, status=202)
