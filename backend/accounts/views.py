from django.contrib.auth import get_user_model
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import generics, status, viewsets
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import PushSubscription
from .permissions import IsAdminOrAbove, IsSuperAdmin
from .serializers import (
    PushSubscriptionSerializer,
    UserMeSerializer,
    UserSerializer,
)
from core.usage import enforce_limit

User = get_user_model()


class UserMeView(generics.RetrieveAPIView):
    serializer_class = UserMeSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return self.request.user


class UserViewSet(viewsets.ModelViewSet):
    serializer_class = UserSerializer
    permission_classes = [IsSuperAdmin]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ["role", "is_active"]
    search_fields = ["email", "first_name", "last_name", "username"]
    ordering_fields = ["date_joined", "first_name", "role"]
    ordering = ["-date_joined"]

    def get_queryset(self):
        return User.objects.filter(organization=self.request.user.organization)

    def perform_create(self, serializer):
        enforce_limit(self.request.user.organization, "users")
        serializer.save(organization=self.request.user.organization)

    def destroy(self, request, *args, **kwargs):
        user = self.get_object()
        if user == request.user:
            return Response(
                {"detail": "You cannot delete your own account."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if user.role == User.Role.SUPERADMIN:
            return Response(
                {"detail": "Superadmin accounts cannot be deactivated through the API."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        user.is_active = False
        user.save()
        return Response(status=status.HTTP_204_NO_CONTENT)


class AssigneeListView(generics.ListAPIView):
    """Returns active administrators available for lead assignment."""

    serializer_class = UserMeSerializer
    permission_classes = [IsAdminOrAbove]

    def get_queryset(self):
        return User.objects.filter(organization=self.request.user.organization, role=User.Role.ADMIN, is_active=True)


class PushSubscribeView(APIView):
    permission_classes = [IsAdminOrAbove]

    def post(self, request):
        endpoint = request.data.get("endpoint")
        p256dh = request.data.get("p256dh", request.data.get("keys", {}).get("p256dh", ""))
        auth = request.data.get("auth", request.data.get("keys", {}).get("auth", ""))

        if not endpoint or not p256dh or not auth:
            return Response(
                {"detail": "endpoint, p256dh, and auth are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        sub, created = PushSubscription.objects.update_or_create(
            endpoint=endpoint,
            defaults={
                "user": request.user,
                "p256dh": p256dh,
                "auth": auth,
                "is_active": True,
            },
        )
        serializer = PushSubscriptionSerializer(sub)
        return Response(serializer.data, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)

    def delete(self, request):
        endpoint = request.data.get("endpoint")
        if not endpoint:
            return Response(
                {"detail": "endpoint is required."}, status=status.HTTP_400_BAD_REQUEST
            )
        PushSubscription.objects.filter(
            user=request.user, endpoint=endpoint
        ).update(is_active=False)
        return Response(status=status.HTTP_204_NO_CONTENT)
