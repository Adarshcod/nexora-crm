from django.db import transaction
from django.db.models.signals import post_delete, post_save, pre_save
from django.dispatch import receiver

from leads.models import Lead

from .models import Campaign, WAAutomationRule


@receiver(post_delete, sender=Campaign)
def delete_private_campaign_media(sender, instance, **kwargs):
    if instance.media_file:
        instance.media_file.delete(save=False)


@receiver(pre_save, sender=Lead)
def remember_previous_lead_status(sender, instance, **kwargs):
    if not instance.pk:
        instance._previous_automation_status = None
        return
    instance._previous_automation_status = (
        Lead.objects.filter(pk=instance.pk).values_list("status", flat=True).first()
    )


@receiver(post_save, sender=Lead)
def enqueue_lead_automations(sender, instance, created, **kwargs):
    previous_status = getattr(instance, "_previous_automation_status", None)
    if created:
        trigger = WAAutomationRule.Trigger.LEAD_CREATED
        event_key = f"lead:{instance.pk}:created"
        context = {"source": instance.source, "status": instance.status}
    elif previous_status is not None and previous_status != instance.status:
        trigger = WAAutomationRule.Trigger.LEAD_STATUS_CHANGED
        event_key = (
            f"lead:{instance.pk}:status:{previous_status}:{instance.status}:"
            f"{instance.updated_at.isoformat()}"
        )
        context = {"old_status": previous_status, "new_status": instance.status}
    else:
        return

    lead_id = instance.pk

    def enqueue():
        from .services.automation import enqueue_automation_rules

        enqueue_automation_rules(
            trigger=trigger,
            lead_id=lead_id,
            event_key=event_key,
            context=context,
        )

    transaction.on_commit(enqueue, robust=True)
