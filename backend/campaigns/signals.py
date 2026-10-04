from django.db.models.signals import post_delete
from django.dispatch import receiver

from .models import Campaign


@receiver(post_delete, sender=Campaign)
def delete_private_campaign_media(sender, instance, **kwargs):
    if instance.media_file:
        instance.media_file.delete(save=False)
