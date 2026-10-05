from django.conf import settings
from rest_framework.permissions import BasePermission


def _has_workspace_access(user):
    if user.organization_id:
        return user.organization.status != "suspended"
    return settings.ALLOW_LEGACY_ORGLESS_USERS


class IsSuperAdmin(BasePermission):
    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and request.user.role == "superadmin"
            and _has_workspace_access(request.user)
        )


class IsAdminOrAbove(BasePermission):
    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and request.user.role in ("superadmin", "admin")
            and _has_workspace_access(request.user)
        )


class IsWorkspaceOwner(BasePermission):
    """Owner permission for recovery paths such as billing, even if suspended."""

    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and request.user.role == "superadmin"
            and request.user.organization_id
        )
