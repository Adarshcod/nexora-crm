from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import AssigneeListView, PushSubscribeView, UserMeView, UserViewSet

router = DefaultRouter()
router.register("", UserViewSet, basename="users")

urlpatterns = [
    path("me/", UserMeView.as_view(), name="user-me"),
    path("assignees/", AssigneeListView.as_view(), name="assignee-list"),
    path("push/subscribe/", PushSubscribeView.as_view(), name="push-subscribe"),
    path("", include(router.urls)),
]
