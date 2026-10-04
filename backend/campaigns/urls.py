from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    CampaignViewSet,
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
router.register("whatsapp/inbound", WhatsAppInboundViewSet, basename="whatsapp-inbound")
router.register("website-events", WebsiteLeadEventViewSet, basename="website-events")

urlpatterns = [
    path("integrations/website-leads/", WebsiteLeadEventIngestView.as_view(), name="website-lead-integration"),
    path("website-events/ingest/", WebsiteLeadEventIngestView.as_view(), name="website-event-ingest"),
    path("whatsapp/config/", WhatsAppIntegrationView.as_view(), name="whatsapp-config"),
    path("whatsapp/connection/", WhatsAppConnectionView.as_view(), name="whatsapp-connection"),
    path("whatsapp/webhook/", WhatsAppWebhookView.as_view(), name="whatsapp-webhook"),
    path("", include(router.urls)),
]
