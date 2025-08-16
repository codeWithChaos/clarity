from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from projects.models import ProjectMembership
from .models import ChatRoom


@receiver(post_save, sender=ProjectMembership)
def create_chat_room_on_member_add(sender, instance, created, **kwargs):
    """
    Create a chat room when a project gets its second member
    """
    if created:
        project = instance.project
        member_count = project.get_member_count()
        
        # Create chat room if project now has 2+ members and doesn't have one yet
        if member_count >= 2 and not hasattr(project, 'chat_room'):
            ChatRoom.objects.get_or_create(
                project=project,
                defaults={'is_active': True}
            )


@receiver(post_delete, sender=ProjectMembership)
def deactivate_chat_room_on_member_remove(sender, instance, **kwargs):
    """
    Deactivate chat room when project drops below 2 members
    """
    project = instance.project
    member_count = project.get_member_count()
    
    # Deactivate chat room if project now has less than 2 members
    if member_count < 2 and hasattr(project, 'chat_room'):
        chat_room = project.chat_room
        chat_room.is_active = False
        chat_room.save()
