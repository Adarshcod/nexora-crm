from django.contrib import admin

from .models import (
    Activity,
    CustomField,
    CustomFieldValue,
    DataImport,
    Lead,
    Note,
    Reminder,
)


class NoteInline(admin.TabularInline):
    model = Note
    extra = 0
    readonly_fields = ["created_by", "created_at"]


class ReminderInline(admin.TabularInline):
    model = Reminder
    extra = 0
    readonly_fields = ["created_by", "created_at", "completed_at", "notified"]


class CustomFieldValueInline(admin.TabularInline):
    model = CustomFieldValue
    extra = 0


@admin.register(Lead)
class LeadAdmin(admin.ModelAdmin):
    list_display = ["name", "phone", "course", "city", "status", "source", "assigned_to", "created_at"]
    list_filter = ["status", "source", "city", "created_at"]
    search_fields = ["name", "phone", "email", "course", "city"]
    raw_id_fields = ["assigned_to", "created_by"]
    readonly_fields = ["created_at", "updated_at"]
    inlines = [NoteInline, ReminderInline, CustomFieldValueInline]


@admin.register(DataImport)
class DataImportAdmin(admin.ModelAdmin):
    list_display = ["file_name", "status", "total_rows", "imported", "updated", "errors", "uploaded_by", "created_at"]
    list_filter = ["status", "created_at"]
    readonly_fields = ["created_at", "error_log"]
    raw_id_fields = ["uploaded_by"]


@admin.register(Note)
class NoteAdmin(admin.ModelAdmin):
    list_display = ["lead", "created_by", "created_at", "text_preview"]
    list_filter = ["created_at"]
    search_fields = ["lead__name", "text"]
    raw_id_fields = ["lead", "created_by"]
    readonly_fields = ["created_at"]

    def text_preview(self, obj):
        return obj.text[:80] + "..." if len(obj.text) > 80 else obj.text
    text_preview.short_description = "Note"


@admin.register(Reminder)
class ReminderAdmin(admin.ModelAdmin):
    list_display = ["lead", "assigned_to", "reminder_at", "status", "notified", "created_at"]
    list_filter = ["status", "notified", "reminder_at"]
    search_fields = ["lead__name", "note", "assigned_to__email"]
    raw_id_fields = ["lead", "assigned_to", "created_by"]
    readonly_fields = ["created_at", "completed_at"]


@admin.register(Activity)
class ActivityAdmin(admin.ModelAdmin):
    list_display = ["lead", "user", "action_type", "description_preview", "created_at"]
    list_filter = ["action_type", "created_at"]
    search_fields = ["lead__name", "description"]
    raw_id_fields = ["lead", "user"]
    readonly_fields = ["created_at"]

    def description_preview(self, obj):
        return obj.description[:80] + "..." if len(obj.description) > 80 else obj.description
    description_preview.short_description = "Description"


@admin.register(CustomField)
class CustomFieldAdmin(admin.ModelAdmin):
    list_display = ["label", "field_type", "required", "order", "is_active", "created_at"]
    list_filter = ["field_type", "is_active", "required"]
    search_fields = ["label"]
    list_editable = ["order", "is_active"]
    readonly_fields = ["created_at"]


@admin.register(CustomFieldValue)
class CustomFieldValueAdmin(admin.ModelAdmin):
    list_display = ["lead", "field", "value_preview"]
    search_fields = ["lead__name", "field__label"]
    raw_id_fields = ["lead", "field"]

    def value_preview(self, obj):
        return obj.value[:80] + "..." if len(obj.value) > 80 else obj.value
    value_preview.short_description = "Value"
