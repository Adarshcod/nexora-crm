from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from campaigns.models import WAAutomationRule, WAAutomationRun


def enqueue_automation_rules(*, trigger, lead_id, event_key, context=None):
    """Create idempotent runs for every active rule matching a CRM event."""
    from leads.models import Lead

    try:
        lead = Lead.objects.get(pk=lead_id)
    except Lead.DoesNotExist:
        return 0

    rules = WAAutomationRule.objects.filter(
        organization=lead.organization,
        trigger=trigger,
        is_active=True,
        template__is_active=True,
        template__status="APPROVED",
    )
    rules = rules.filter(lead_source__in=["", lead.source])
    if trigger == WAAutomationRule.Trigger.LEAD_STATUS_CHANGED:
        rules = rules.filter(trigger_status__in=["", lead.status])

    now = timezone.now()
    queued = []
    for rule in rules.select_related("template"):
        scheduled_for = now + timedelta(minutes=rule.delay_minutes)
        run, created = WAAutomationRun.objects.get_or_create(
            rule=rule,
            event_key=event_key,
            defaults={
                "organization": lead.organization,
                "lead": lead,
                "trigger_context": context or {},
                "scheduled_for": scheduled_for,
            },
        )
        if created:
            queued.append((run.id, scheduled_for))

    if queued:
        from campaigns.tasks import send_automation_run

        def schedule_runs():
            for run_id, scheduled_for in queued:
                if scheduled_for > timezone.now():
                    send_automation_run.apply_async(args=[run_id], eta=scheduled_for)
                else:
                    send_automation_run.delay(run_id)

        transaction.on_commit(schedule_runs, robust=True)
    return len(queued)
