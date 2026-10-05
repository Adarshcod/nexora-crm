import uuid

from .models import AuditLog


def client_ip(request):
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
    return (forwarded.split(",")[0].strip() if forwarded else request.META.get("REMOTE_ADDR")) or None


class RequestIDMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.request_id = uuid.uuid4()
        response = self.get_response(request)
        response["X-Request-ID"] = str(request.request_id)
        return response


class AuditMiddleware:
    SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}
    EXCLUDED_PREFIXES = ("/health/", "/api/token/", "/api/password-reset/", "/api/webhooks/")

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        user = getattr(request, "user", None)
        organization = getattr(user, "organization", None) if getattr(user, "is_authenticated", False) else None
        if (
            organization
            and request.method not in self.SAFE_METHODS
            and not request.path.startswith(self.EXCLUDED_PREFIXES)
        ):
            AuditLog.objects.create(
                organization=organization,
                actor=user,
                action=f"api.{request.method.lower()}",
                method=request.method,
                path=request.path[:500],
                metadata={"status_code": response.status_code},
                ip_address=client_ip(request),
                request_id=getattr(request, "request_id", uuid.uuid4()),
            )
        return response
