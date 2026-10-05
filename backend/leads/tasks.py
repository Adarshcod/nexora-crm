import json
import logging
import re
import traceback

import pandas as pd
from celery import shared_task
from django.conf import settings
from django.utils import timezone

from .models import Activity, CustomField, CustomFieldValue, DataImport, Lead, Reminder

logger = logging.getLogger(__name__)

COLUMN_MAP = {
    "name": ["name", "student name", "full name", "student_name", "fullname", "learner name"],
    "phone": ["phone", "mobile", "contact", "whatsapp", "phone number", "mobile number", "contact number", "whatsapp number", "mob"],
    "email": ["email", "email id", "e-mail", "email address", "mail"],
    "course": ["course", "program", "batch", "stream", "programme", "class", "course name"],
    "city": ["city", "location", "place", "town", "district", "area"],
    "notes": [
        "notes",
        "note",
        "remark",
        "remarks",
        "lead remark",
        "lead remarks",
        "follow up remark",
        "follow up remarks",
        "followup remark",
        "followup remarks",
        "comment",
        "comments",
        "feedback",
        "observation",
        "observations",
        "disposition",
    ],
    "whatsapp_opt_in": ["whatsapp opt in", "whatsapp consent", "wa opt in"],
    "whatsapp_opt_in_source": ["whatsapp opt in source", "consent source"],
}


REMARK_HEADER_TOKENS = {
    "comment",
    "comments",
    "disposition",
    "feedback",
    "note",
    "notes",
    "observation",
    "observations",
    "remark",
    "remarks",
}

REMARK_HEADER_PHRASES = {
    "action taken",
    "admission response",
    "admin response",
    "call details",
    "call outcome",
    "call response",
    "call summary",
    "conversation summary",
    "counselling response",
    "counseling response",
    "customer response",
    "discussion summary",
    "follow up details",
    "follow up history",
    "follow up response",
    "lead response",
    "next action",
    "student response",
}


def normalise_column_name(col):
    value = str(col).strip()
    # Support human, snake_case, kebab-case, and camelCase spreadsheet headers.
    value = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", value)
    value = re.sub(r"(?<=[A-Za-z])(?=[0-9])|(?<=[0-9])(?=[A-Za-z])", " ", value)
    return re.sub(r"[^a-z0-9]+", " ", value.lower()).strip()


def is_remark_column(column):
    """Return whether a spreadsheet header semantically represents a remark."""
    normalised = normalise_column_name(column)
    tokens = set(normalised.split())
    if tokens & REMARK_HEADER_TOKENS:
        return True
    padded = f" {normalised} "
    return any(f" {phrase} " in padded for phrase in REMARK_HEADER_PHRASES)


def map_columns(df):
    normalised = {normalise_column_name(c): c for c in df.columns}
    mapped = {}
    for target, variants in COLUMN_MAP.items():
        for variant in variants:
            normalised_variant = normalise_column_name(variant)
            if normalised_variant in normalised:
                mapped[target] = normalised[normalised_variant]
                break

    # Exact aliases remain preferred, but descriptive headers such as
    # "Sales rep latest remarks" and "Last call outcome" are also accepted.
    if "notes" not in mapped:
        mapped["notes"] = next(
            (column for column in df.columns if is_remark_column(column)),
            None,
        )
        if mapped["notes"] is None:
            mapped.pop("notes")
    return mapped


def normalise_phone(raw):
    if pd.isna(raw) or str(raw).strip() == "":
        return None
    digits = re.sub(r"[^0-9]", "", str(raw).strip())
    if digits.startswith("91") and len(digits) == 12:
        digits = digits[2:]
    if digits.startswith("0") and len(digits) == 11:
        digits = digits[1:]
    if len(digits) != 10:
        return None
    return f"+91{digits}"


@shared_task
def process_import(import_id):
    try:
        data_import = DataImport.objects.get(id=import_id)
    except DataImport.DoesNotExist:
        return

    error_log = []
    imported_count = 0
    updated_count = 0
    skipped_count = 0
    error_count = 0

    try:
        file_path = data_import.file.path
        if file_path.endswith(".csv"):
            df = pd.read_csv(file_path, dtype=str)
        else:
            df = pd.read_excel(file_path, dtype=str)

        df = df.fillna("")
        data_import.total_rows = len(df)
        data_import.save(update_fields=["total_rows"])

        col_map = map_columns(df)
        normalised_columns = {
            normalise_column_name(column): column for column in df.columns
        }
        custom_field_columns = {
            field: normalised_columns.get(normalise_column_name(field.label))
            for field in CustomField.objects.filter(
                organization=data_import.organization, is_active=True
            )
        }

        if "phone" not in col_map:
            data_import.status = DataImport.Status.FAILED
            data_import.errors = len(df)
            data_import.error_log = [{"row": 0, "reason": "No phone/mobile column found in file"}]
            data_import.save()
            return

        if "name" not in col_map:
            data_import.status = DataImport.Status.FAILED
            data_import.errors = len(df)
            data_import.error_log = [{"row": 0, "reason": "No name column found in file"}]
            data_import.save()
            return

        for idx, row in df.iterrows():
            row_num = idx + 2

            raw_phone = row.get(col_map["phone"], "")
            phone = normalise_phone(raw_phone)
            if not phone:
                error_log.append({"row": row_num, "reason": f"Invalid phone: {raw_phone}"})
                error_count += 1
                continue

            name = str(row.get(col_map["name"], "")).strip()
            if not name:
                error_log.append({"row": row_num, "reason": "Empty name"})
                error_count += 1
                continue

            defaults = {
                "name": name,
                "source": Lead.Source.IMPORT,
            }

            if "email" in col_map:
                email_val = str(row.get(col_map["email"], "")).strip()
                if email_val:
                    defaults["email"] = email_val
            if "course" in col_map:
                course_val = str(row.get(col_map["course"], "")).strip()
                if course_val:
                    defaults["course"] = course_val
            if "city" in col_map:
                city_val = str(row.get(col_map["city"], "")).strip()
                if city_val:
                    defaults["city"] = city_val
            if "notes" in col_map:
                notes_val = str(row.get(col_map["notes"], "")).strip()
                if notes_val:
                    defaults["notes"] = notes_val
            if "whatsapp_opt_in" in col_map:
                consent_value = str(row.get(col_map["whatsapp_opt_in"], "")).strip().lower()
                defaults["whatsapp_opt_in"] = consent_value in {"yes", "true", "1", "y"}
                defaults["whatsapp_opted_in_at"] = (
                    timezone.now() if defaults["whatsapp_opt_in"] else None
                )
            if "whatsapp_opt_in_source" in col_map:
                defaults["whatsapp_opt_in_source"] = str(
                    row.get(col_map["whatsapp_opt_in_source"], "")
                ).strip()

            if data_import.uploaded_by_id:
                defaults["created_by_id"] = data_import.uploaded_by_id

            try:
                lead, created = Lead.objects.get_or_create(
                    organization=data_import.organization,
                    phone=phone,
                    defaults=defaults,
                )
                if not created:
                    # Re-imports update spreadsheet-managed values without
                    # rewriting how the lead originally entered the CRM.
                    update_fields = []
                    for field, value in defaults.items():
                        if field in {"source", "created_by_id"}:
                            continue
                        setattr(lead, field, value)
                        update_fields.append(field)
                    if update_fields:
                        lead.save(update_fields=[*update_fields, "updated_at"])
                for field, column in custom_field_columns.items():
                    if column is None:
                        continue
                    value = str(row.get(column, "")).strip()
                    CustomFieldValue.objects.update_or_create(
                        lead=lead,
                        field=field,
                        defaults={"value": value},
                    )
                Activity.objects.create(
                    lead=lead,
                    user=data_import.uploaded_by,
                    action_type=Activity.ActionType.IMPORTED,
                    description=(
                        f"Lead imported from {data_import.file_name}"
                        if created
                        else f"Lead updated from {data_import.file_name}"
                    ),
                    metadata={
                        "import_id": data_import.id,
                        "file_name": data_import.file_name,
                        "row": row_num,
                        "created": created,
                    },
                )
                if created:
                    imported_count += 1
                else:
                    updated_count += 1
            except Exception as e:
                error_log.append({"row": row_num, "reason": str(e)})
                error_count += 1

        data_import.imported = imported_count
        data_import.updated = updated_count
        data_import.skipped = skipped_count
        data_import.errors = error_count
        data_import.error_log = error_log
        data_import.status = DataImport.Status.DONE
        data_import.save()

    except Exception:
        data_import.status = DataImport.Status.FAILED
        data_import.error_log = [{"row": 0, "reason": traceback.format_exc()}]
        data_import.save()


# ──────────────────── Reminder Notification Task ────────────────────
@shared_task
def check_due_reminders():
    """
    Runs every minute via Celery Beat.
    Finds pending reminders whose reminder_at <= now and sends web push
    notifications to the assigned user. Also marks overdue ones.
    """
    now = timezone.now()

    # Mark overdue reminders
    Reminder.objects.filter(
        status=Reminder.Status.PENDING,
        reminder_at__lt=now,
    ).exclude(notified=True).update(status=Reminder.Status.OVERDUE)

    # Get reminders due in the next minute that haven't been notified
    due_reminders = Reminder.objects.filter(
        status__in=[Reminder.Status.PENDING, Reminder.Status.OVERDUE],
        reminder_at__lte=now,
        notified=False,
    ).select_related("lead", "assigned_to")

    for reminder in due_reminders:
        try:
            _send_push_for_reminder(reminder)
            reminder.notified = True
            reminder.save(update_fields=["notified"])
        except Exception as e:
            logger.error(f"Failed to send push for reminder {reminder.id}: {e}")


def _send_push_for_reminder(reminder):
    """Send web push notification for a single reminder."""
    try:
        from pywebpush import webpush, WebPushException
    except ImportError:
        logger.warning("pywebpush not installed, skipping push notification")
        return

    vapid_private_key = getattr(settings, "VAPID_PRIVATE_KEY", "")
    vapid_claims = {"sub": f"mailto:{getattr(settings, 'VAPID_ADMIN_EMAIL', 'admin@example.com')}"}

    if not vapid_private_key:
        logger.warning("VAPID_PRIVATE_KEY not configured, skipping push notification")
        return

    # Get all active push subscriptions for the assigned user
    subscriptions = reminder.assigned_to.push_subscriptions.filter(is_active=True)

    payload = json.dumps({
        "title": f"⏰ Reminder: {reminder.lead.name}",
        "body": reminder.note[:200],
        "url": f"/leads/{reminder.lead.id}",
        "tag": f"reminder-{reminder.id}",
    })

    for sub in subscriptions:
        try:
            webpush(
                subscription_info={
                    "endpoint": sub.endpoint,
                    "keys": {"p256dh": sub.p256dh, "auth": sub.auth},
                },
                data=payload,
                vapid_private_key=vapid_private_key,
                vapid_claims=vapid_claims,
            )
        except Exception as e:
            logger.error(f"Push notification failed for subscription {sub.id}: {e}")
            # Deactivate invalid subscriptions (410 Gone)
            if hasattr(e, "response") and getattr(e.response, "status_code", None) == 410:
                sub.is_active = False
                sub.save(update_fields=["is_active"])
