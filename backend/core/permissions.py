from rest_framework.permissions import BasePermission


class HasOrganization(BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.organization_id)
