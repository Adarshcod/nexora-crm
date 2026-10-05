from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    CampaignViewSet,
    WAAutomationRuleViewSet,
    WAAutomationRunViewSet,
    WATemplateViewSet,
    WhatsAppConnectionView,
    WhatsAppInboundViewSet,
    WhatsAppIntegrationView,
    WhatsAppWebhookView,
)
from .website_events import WebsiteLeadEventIngestView, WebsiteLeadEventViewSet

router = DefaultRouter()
router.register("templates", WATemplateViewSet, basename="wa-templates")
router.register("campaigns", CampaignViewSet, basename="campaigns")
router.register("automations", WAAutomationRuleViewSet, basename="wa-automations")
router.register("automation-runs", WAAutomationRunViewSet, basename="wa-automation-runs")
router.register("whatsapp/inbound", WhatsAppInboundViewSet, basename="whatsapp-inbound")
router.register("website-events", WebsiteLeadEventViewSet, basename="website-events")

urlpatterns = [
    path("integrations/website-leads/<slug:workspace_slug>/", WebsiteLeadEventIngestView.as_view(), name="website-lead-integration"),
    path("whatsapp/config/", WhatsAppIntegrationView.as_view(), name="whatsapp-config"),
    path("whatsapp/connection/", WhatsAppConnectionView.as_view(), name="whatsapp-connection"),
    path("whatsapp/webhook/<slug:workspace_slug>/", WhatsAppWebhookView.as_view(), name="whatsapp-webhook"),
    path("", include(router.urls)),
]
