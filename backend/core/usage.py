import math

from django.conf import settings
from rest_framework.exceptions import PermissionDenied
from django.utils import timezone


def usage_snapshot(organization):
    from accounts.models import User
    from campaigns.models import MessageLog
    from leads.models import Lead
    from leads.models import DataImport
    from campaigns.models import Campaign

    plan = organization.plan
    today = timezone.localdate()
    storage_bytes = 0
    fields = [
        item.media_file
        for item in Campaign.objects.filter(organization=organization).exclude(
            media_file=""
        ).only("media_file")
    ] + [
        item.file
        for item in DataImport.objects.filter(organization=organization)
        .exclude(file="")
        .only("file")
    ]
    for field in fields:
        try:
            storage_bytes += field.storage.size(field.name)
        except (OSError, ValueError):
            continue
    return {
        "users": {"used": User.objects.filter(organization=organization, is_active=True).count(), "limit": plan.max_users},
        "leads": {"used": Lead.objects.filter(organization=organization).count(), "limit": plan.max_leads},
        "monthly_messages": {
            "used": MessageLog.objects.filter(organization=organization, created_at__year=today.year, created_at__month=today.month).count(),
            "limit": plan.monthly_messages,
        },
        "storage_mb": {
            "used": math.ceil(storage_bytes / (1024 * 1024)),
            "limit": plan.storage_mb,
        },
    }


def enforce_limit(organization, resource, amount=1):
    if organization is None and settings.ALLOW_LEGACY_ORGLESS_USERS:
        return
    item = usage_snapshot(organization)[resource]
    if item["used"] + amount > item["limit"]:
        raise PermissionDenied(f"Your plan's {resource.replace('_', ' ')} limit has been reached.")


def enforce_storage_limit(organization, upload_size):
    if not upload_size:
        return
    additional_mb = math.ceil(upload_size / (1024 * 1024))
    enforce_limit(organization, "storage_mb", additional_mb)
