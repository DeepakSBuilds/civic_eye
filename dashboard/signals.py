from django.db.models.signals import post_save,pre_save
from django.contrib.auth.models import User
from django.dispatch import receiver
from .models import Ticket, Profile
from django.utils import timezone

@receiver(post_save, sender=User)
def create_or_update_profile(sender, instance, created, **kwargs):
    """
    Automatically create a Profile for new users,
    or find the existing profile for old users.
    """
    if created:
        # If a new user is created, make a new profile.
        Profile.objects.create(user=instance)
    else:
        # If an existing user is saved, check if they have a profile.
        # If not (like your old admin users), create one for them.
        try:
            instance.profile.save()
        except Profile.DoesNotExist:
            Profile.objects.create(user=instance)



@receiver(pre_save, sender=Ticket)
def set_resolved_date(sender, instance, **kwargs):
    """
    If the status changes to 'Resolved', automatically set the resolved_at timestamp.
    """
    if instance.pk:  # Only check for existing tickets (updates)
        try:
            old_ticket = Ticket.objects.get(pk=instance.pk)
            # Check if status changed from 'Something Else' -> 'Resolved'
            if instance.status == 'Resolved' and old_ticket.status != 'Resolved':
                instance.resolved_at = timezone.now()
                print(f"Ticket {instance.id} marked as Resolved at {instance.resolved_at}")

            # Optional: If they re-open the ticket, clear the date
            elif instance.status != 'Resolved' and old_ticket.status == 'Resolved':
                instance.resolved_at = None
        except Ticket.DoesNotExist:
            pass