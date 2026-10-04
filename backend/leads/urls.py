from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    ActivityViewSet,
    CustomFieldViewSet,
    DashboardView,
    DataImportViewSet,
    LeadViewSet,
    MyRemindersView,
    NoteViewSet,
    ReminderViewSet,
)

router = DefaultRouter()
router.register("import", DataImportViewSet, basename="data-import")
router.register("custom-fields", CustomFieldViewSet, basename="custom-fields")
router.register("", LeadViewSet, basename="leads")

# Nested routers for notes / reminders / activities under a lead
note_router = DefaultRouter()
note_router.register("", NoteViewSet, basename="lead-notes")

reminder_router = DefaultRouter()
reminder_router.register("", ReminderViewSet, basename="lead-reminders")

activity_router = DefaultRouter()
activity_router.register("", ActivityViewSet, basename="lead-activities")

urlpatterns = [
    path("dashboard/", DashboardView.as_view(), name="dashboard"),
    path("my-reminders/", MyRemindersView.as_view(), name="my-reminders"),
    # Nested under /api/leads/<lead_pk>/notes/
    path("<int:lead_pk>/notes/", include(note_router.urls)),
    # Nested under /api/leads/<lead_pk>/reminders/
    path("<int:lead_pk>/reminders/", include(reminder_router.urls)),
    # Nested under /api/leads/<lead_pk>/activities/
    path("<int:lead_pk>/activities/", include(activity_router.urls)),
    path("", include(router.urls)),
]
