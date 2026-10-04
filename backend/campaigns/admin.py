from django.contrib import admin

from .models import Campaign, MessageLog, WATemplate, WebsiteLeadEvent


@admin.register(WATemplate)
class WATemplateAdmin(admin.ModelAdmin):
    list_display = ["name", "display_name", "is_active", "created_by", "created_at"]
    list_filter = ["is_active"]
    search_fields = ["name", "display_name"]


@admin.register(Campaign)
class CampaignAdmin(admin.ModelAdmin):
    list_display = ["name", "campaign_type", "template", "status", "scheduled_at", "created_by", "created_at"]
    list_filter = ["status", "campaign_type", "created_at"]
    search_fields = ["name"]
    autocomplete_fields = ["template", "leads", "created_by"]

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "template":
            kwargs["queryset"] = WATemplate.objects.filter(is_active=True)
        return super().formfield_for_foreignkey(db_field, request, **kwargs)


@admin.register(MessageLog)
class MessageLogAdmin(admin.ModelAdmin):
    list_display = ["lead", "campaign", "wa_message_id", "status", "sent_at", "delivered_at", "read_at"]
    list_filter = ["status", "sent_at"]
    search_fields = ["wa_message_id", "lead__phone", "lead__name"]
    autocomplete_fields = ["campaign", "lead"]
    readonly_fields = ["sent_at", "delivered_at", "read_at"]


@admin.register(WebsiteLeadEvent)
class WebsiteLeadEventAdmin(admin.ModelAdmin):
    list_display = ["event_id", "event_type", "name", "phone", "action_status", "received_at"]
    list_filter = ["event_type", "action_status", "received_at"]
    search_fields = ["event_id", "name", "phone", "email"]
    readonly_fields = [
        "event_id", "event_type", "lead", "name", "phone", "email",
        "payload", "payload_sha256", "required_action", "action_status",
        "actioned_by", "actioned_at", "received_at",
    ]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
