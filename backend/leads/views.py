import os
from datetime import timedelta

from django.db.models import Count, Max, OuterRef, Q, Subquery
from django.utils import timezone
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsAdminOrAbove
from campaigns.models import WebsiteLeadEvent
from core.usage import enforce_limit, enforce_storage_limit

from .models import (
    Activity,
    CustomField,
    CustomFieldValue,
    DataImport,
    Lead,
    Note,
    Reminder,
)
from .serializers import (
    ActivitySerializer,
    CustomFieldSerializer,
    CustomFieldValueSerializer,
    DataImportSerializer,
    LeadDetailSerializer,
    LeadSerializer,
    NoteSerializer,
    ReminderSerializer,
)
from .tasks import process_import


# ──────────────────── helpers ────────────────────
def log_activity(lead, user, action_type, description, metadata=None):
    """Shorthand to create an Activity record."""
    Activity.objects.create(
        lead=lead,
        user=user,
        action_type=action_type,
        description=description,
        metadata=metadata or {},
    )


# ──────────────────── Lead ────────────────────
class LeadViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAdminOrAbove]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = [
        "status",
        "source",
        "assigned_to",
        "city",
        "course",
        "contact_status",
    ]
    search_fields = ["name", "phone", "email", "course", "city", "notes"]
    ordering_fields = ["created_at", "updated_at", "name", "status"]
    ordering = ["-created_at"]

    def get_queryset(self):
        latest_website_event = WebsiteLeadEvent.objects.filter(
            lead_id=OuterRef("pk")
        ).order_by("-received_at")
        latest_pending_website_event = latest_website_event.filter(
            action_status__in=[
                WebsiteLeadEvent.ActionStatus.PENDING,
                WebsiteLeadEvent.ActionStatus.IN_PROGRESS,
            ]
        )
        qs = Lead.objects.filter(organization=self.request.user.organization).select_related("assigned_to", "created_by").annotate(
            last_message_contacted_at=Max("message_logs__sent_at"),
            website_event_count=Count("website_events", distinct=True),
            pending_website_actions=Count(
                "website_events",
                filter=Q(
                    website_events__action_status__in=[
                        WebsiteLeadEvent.ActionStatus.PENDING,
                        WebsiteLeadEvent.ActionStatus.IN_PROGRESS,
                    ]
                ),
                distinct=True,
            ),
            latest_website_activity_at=Max("website_events__received_at"),
            latest_website_event_type=Subquery(
                latest_website_event.values("event_type")[:1]
            ),
            website_required_action=Subquery(
                latest_pending_website_event.values("required_action")[:1]
            ),
        )
        return qs

    def get_serializer_class(self):
        if self.action == "retrieve":
            return LeadDetailSerializer
        return LeadSerializer

    def perform_create(self, serializer):
        enforce_limit(self.request.user.organization, "leads")
        lead = serializer.save(
            organization=self.request.user.organization,
            created_by=self.request.user,
            source=Lead.Source.MANUAL,
        )
        if lead.whatsapp_opt_in:
            lead.whatsapp_opted_in_at = timezone.now()
            lead.save(update_fields=["whatsapp_opted_in_at", "updated_at"])
        log_activity(lead, self.request.user, Activity.ActionType.LEAD_CREATED, f"Lead created: {lead.name}")

    def perform_update(self, serializer):
        old_status = serializer.instance.status
        old_assigned = serializer.instance.assigned_to_id
        old_contact_status = serializer.instance.contact_status
        old_remark = serializer.instance.notes
        old_opt_in = serializer.instance.whatsapp_opt_in
        lead = serializer.save()

        if lead.whatsapp_opt_in != old_opt_in:
            lead.whatsapp_opted_in_at = timezone.now() if lead.whatsapp_opt_in else None
            if not lead.whatsapp_opt_in:
                lead.whatsapp_opt_in_source = ""
            lead.save(
                update_fields=[
                    "whatsapp_opted_in_at",
                    "whatsapp_opt_in_source",
                    "updated_at",
                ]
            )
            log_activity(
                lead,
                self.request.user,
                Activity.ActionType.LEAD_UPDATED,
                f"WhatsApp consent {'granted' if lead.whatsapp_opt_in else 'revoked'}",
            )

        if lead.notes != old_remark:
            log_activity(
                lead,
                self.request.user,
                Activity.ActionType.LEAD_UPDATED,
                "Lead remark updated",
                {"old_remark": old_remark, "new_remark": lead.notes},
            )

        if lead.contact_status != old_contact_status:
            lead.contacted_at = (
                timezone.now()
                if lead.contact_status == Lead.ContactStatus.CONTACTED
                else None
            )
            lead.save(update_fields=["contacted_at", "updated_at"])
            log_activity(
                lead,
                self.request.user,
                Activity.ActionType.LEAD_UPDATED,
                f"Contact status changed to {lead.get_contact_status_display()}",
                {
                    "old_contact_status": old_contact_status,
                    "new_contact_status": lead.contact_status,
                },
            )

        if lead.status != old_status:
            log_activity(
                lead,
                self.request.user,
                Activity.ActionType.STATUS_CHANGED,
                f"Status changed from {old_status} to {lead.status}",
                {"old_status": old_status, "new_status": lead.status},
            )

        if lead.assigned_to_id != old_assigned:
            log_activity(
                lead,
                self.request.user,
                Activity.ActionType.ASSIGNED,
                f"Lead assigned to {lead.assigned_to}",
                {"old_assigned_to": old_assigned, "new_assigned_to": lead.assigned_to_id},
            )

    @action(detail=False, methods=["get"], url_path="filter-options")
    def filter_options(self, request):
        queryset = self.get_queryset()
        return Response(
            {
                "cities": list(
                    queryset.exclude(city="")
                    .order_by("city")
                    .values_list("city", flat=True)
                    .distinct()
                ),
                "courses": list(
                    queryset.exclude(course="")
                    .order_by("course")
                    .values_list("course", flat=True)
                    .distinct()
                ),
            }
        )

    @action(detail=False, methods=["get"], url_path="reminder-summary")
    def reminder_summary(self, request):
        now = timezone.now()
        reminder_qs = Reminder.objects.select_related("lead", "assigned_to")
        active = reminder_qs.filter(
            status__in=[Reminder.Status.PENDING, Reminder.Status.OVERDUE]
        )
        overdue = active.filter(reminder_at__lt=now)
        today = active.filter(reminder_at__date=now.date())
        upcoming = active.filter(
            reminder_at__gt=now,
            reminder_at__lte=now + timedelta(days=7),
        )
        next_reminders = active.filter(reminder_at__gte=now).order_by(
            "reminder_at"
        )[:5]
        return Response(
            {
                "pending": active.count(),
                "overdue": overdue.count(),
                "today": today.count(),
                "upcoming": upcoming.count(),
                "next_reminders": ReminderSerializer(
                    next_reminders, many=True
                ).data,
            }
        )

    # Bulk custom field values update: PATCH /api/leads/{id}/custom-fields/
    @action(detail=True, methods=["get", "patch"], url_path="custom-fields")
    def custom_fields(self, request, pk=None):
        lead = self.get_object()

        if request.method == "GET":
            vals = CustomFieldValue.objects.filter(lead=lead, field__organization=request.user.organization).select_related("field")
            return Response(CustomFieldValueSerializer(vals, many=True).data)

        # PATCH — expects {"values": {"<field_id>": "<value>", ...}}
        values_data = request.data.get("values", {})
        results = []
        for field_id_str, value in values_data.items():
            try:
                field = CustomField.objects.get(id=int(field_id_str), organization=request.user.organization, is_active=True)
            except (CustomField.DoesNotExist, ValueError):
                continue
            obj, _ = CustomFieldValue.objects.update_or_create(
                lead=lead, field=field, defaults={"value": value}
            )
            results.append(obj)
        return Response(CustomFieldValueSerializer(results, many=True).data)


# ──────────────────── Notes (nested under lead) ────────────────────
class NoteViewSet(
    mixins.CreateModelMixin,
    mixins.ListModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet,
):
    serializer_class = NoteSerializer
    permission_classes = [IsAdminOrAbove]

    def get_queryset(self):
        return Note.objects.filter(lead_id=self.kwargs["lead_pk"], lead__organization=self.request.user.organization).select_related("created_by")

    def perform_create(self, serializer):
        lead = Lead.objects.get(pk=self.kwargs["lead_pk"], organization=self.request.user.organization)
        note = serializer.save(lead=lead, created_by=self.request.user)
        log_activity(
            lead,
            self.request.user,
            Activity.ActionType.NOTE_ADDED,
            f"Note added: {note.text[:80]}",
        )


# ──────────────────── Reminders (nested under lead) ────────────────────
class ReminderViewSet(viewsets.ModelViewSet):
    serializer_class = ReminderSerializer
    permission_classes = [IsAdminOrAbove]

    def get_queryset(self):
        return Reminder.objects.filter(lead_id=self.kwargs["lead_pk"], lead__organization=self.request.user.organization).select_related(
            "assigned_to", "created_by"
        )

    def perform_create(self, serializer):
        lead = Lead.objects.get(pk=self.kwargs["lead_pk"], organization=self.request.user.organization)
        reminder = serializer.save(lead=lead, created_by=self.request.user)
        log_activity(
            lead,
            self.request.user,
            Activity.ActionType.REMINDER_CREATED,
            f"Reminder set for {reminder.reminder_at}",
        )

    def perform_update(self, serializer):
        old_status = serializer.instance.status
        reminder = serializer.save()
        if reminder.status == Reminder.Status.COMPLETED and old_status != Reminder.Status.COMPLETED:
            reminder.completed_at = timezone.now()
            reminder.save(update_fields=["completed_at"])
            log_activity(
                reminder.lead,
                self.request.user,
                Activity.ActionType.REMINDER_COMPLETED,
                f"Reminder completed: {reminder.note[:80]}",
            )


# ──────────────────── Activities (read-only, nested under lead) ────────────────────
class ActivityViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    serializer_class = ActivitySerializer
    permission_classes = [IsAdminOrAbove]

    def get_queryset(self):
        return Activity.objects.filter(lead_id=self.kwargs["lead_pk"], lead__organization=self.request.user.organization).select_related("user")


# ──────────────────── My Reminders (global, for logged-in user) ────────────────────
class MyRemindersView(APIView):
    permission_classes = [IsAdminOrAbove]

    def get(self, request):
        qs = Reminder.objects.filter(assigned_to=request.user, lead__organization=request.user.organization).select_related("lead", "created_by")
        status_filter = request.query_params.get("status")
        if status_filter:
            qs = qs.filter(status=status_filter)
        else:
            qs = qs.filter(status__in=[Reminder.Status.PENDING, Reminder.Status.OVERDUE])
        serializer = ReminderSerializer(qs[:50], many=True)
        return Response(serializer.data)


# ──────────────────── Custom Fields (admin-only CRUD) ────────────────────
class CustomFieldViewSet(viewsets.ModelViewSet):
    serializer_class = CustomFieldSerializer
    permission_classes = [IsAdminOrAbove]
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_fields = ["field_type", "is_active"]
    ordering_fields = ["order", "created_at"]
    ordering = ["order"]

    def get_queryset(self):
        return CustomField.objects.filter(organization=self.request.user.organization)

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user, organization=self.request.user.organization)

    @action(
        detail=False,
        methods=["get"],
        url_path="active",
        permission_classes=[IsAdminOrAbove],
    )
    def active_fields(self, request):
        """Returns only active custom fields — used by frontend lead forms."""
        fields = CustomField.objects.filter(organization=request.user.organization, is_active=True)
        return Response(CustomFieldSerializer(fields, many=True).data)


# ──────────────────── Dashboard ────────────────────
class DashboardView(APIView):
    permission_classes = [IsAdminOrAbove]

    def get(self, request):
        now = timezone.now()

        lead_qs = Lead.objects.filter(organization=request.user.organization)
        reminder_qs = Reminder.objects.filter(lead__organization=request.user.organization)

        # Lead status breakdown
        status_counts = dict(
            lead_qs.values_list("status").annotate(count=Count("id")).values_list("status", "count")
        )

        # Source breakdown
        source_counts = dict(
            lead_qs.values_list("source").annotate(count=Count("id")).values_list("source", "count")
        )

        # Reminder stats
        pending_reminders = reminder_qs.filter(status=Reminder.Status.PENDING).count()
        overdue_reminders = reminder_qs.filter(
            status__in=[Reminder.Status.PENDING, Reminder.Status.OVERDUE],
            reminder_at__lt=now,
        ).count()
        today_reminders = reminder_qs.filter(
            status__in=[Reminder.Status.PENDING, Reminder.Status.OVERDUE],
            reminder_at__date=now.date(),
        ).count()

        # Recent activity (last 20)
        recent_activities = Activity.objects.filter(lead__organization=request.user.organization).select_related("user", "lead")[:20]

        # Today's new leads
        today_new = lead_qs.filter(created_at__date=now.date()).count()

        # Conversion rate (admitted / total * 100)
        total_leads = lead_qs.count()
        admitted = status_counts.get("admitted", 0)
        conversion_rate = round((admitted / total_leads * 100), 1) if total_leads > 0 else 0

        data = {
            "total_leads": total_leads,
            "today_new_leads": today_new,
            "conversion_rate": conversion_rate,
            "status_breakdown": status_counts,
            "source_breakdown": source_counts,
            "reminders": {
                "pending": pending_reminders,
                "overdue": overdue_reminders,
                "today": today_reminders,
            },
            "recent_activities": ActivitySerializer(recent_activities, many=True).data,
        }

        return Response(data)


# ──────────────────── Data Import ────────────────────
ALLOWED_EXTENSIONS = {".csv", ".xlsx", ".xls"}


class DataImportViewSet(
    mixins.CreateModelMixin,
    mixins.RetrieveModelMixin,
    mixins.ListModelMixin,
    viewsets.GenericViewSet,
):
    serializer_class = DataImportSerializer
    permission_classes = [IsAdminOrAbove]

    def get_queryset(self):
        return DataImport.objects.filter(organization=self.request.user.organization)

    def create(self, request, *args, **kwargs):
        file = request.FILES.get("file")
        if not file:
            return Response(
                {"detail": "No file provided."}, status=status.HTTP_400_BAD_REQUEST
            )

        ext = os.path.splitext(file.name)[1].lower()
        if ext not in ALLOWED_EXTENSIONS:
            return Response(
                {"detail": f"Unsupported file type: {ext}. Allowed: .csv, .xlsx, .xls"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        enforce_storage_limit(request.user.organization, file.size)

        data_import = DataImport.objects.create(
            organization=request.user.organization,
            file_name=file.name,
            file=file,
            uploaded_by=request.user,
        )

        process_import.delay(data_import.id)

        serializer = self.get_serializer(data_import)
        return Response(serializer.data, status=status.HTTP_202_ACCEPTED)
