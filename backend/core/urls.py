from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import AccountDeletionView, AuditLogViewSet, BackupViewSet, BillingCheckoutView, BillingPortalView, DataExportViewSet, IntegrationConnectionViewSet, OnboardingRegisterView, OrganizationView, PasswordResetConfirmView, PasswordResetRequestView, PlanListView, StripeWebhookView

router = DefaultRouter()
router.register("audit-logs", AuditLogViewSet, basename="audit-logs")
router.register("data-exports", DataExportViewSet, basename="data-exports")
router.register("backups", BackupViewSet, basename="backups")
router.register("integrations", IntegrationConnectionViewSet, basename="integrations")

urlpatterns = [
    path("password-reset/request/", PasswordResetRequestView.as_view(), name="password-reset-request"),
    path("password-reset/confirm/", PasswordResetConfirmView.as_view(), name="password-reset-confirm"),
    path("webhooks/stripe/", StripeWebhookView.as_view(), name="stripe-webhook"),
    path("plans/", PlanListView.as_view(), name="plans"),
    path("onboarding/register/", OnboardingRegisterView.as_view(), name="onboarding-register"),
    path("organization/", OrganizationView.as_view(), name="organization"),
    path("billing/checkout/", BillingCheckoutView.as_view(), name="billing-checkout"),
    path("billing/portal/", BillingPortalView.as_view(), name="billing-portal"),
    path("account-deletion/", AccountDeletionView.as_view(), name="account-deletion"),
    path("", include(router.urls)),
]
