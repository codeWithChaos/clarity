from django.db import models
from django.conf import settings
from django.utils import timezone
from projects.models import Project
import uuid
import os


def chat_file_upload_path(instance, filename):
    """Generate upload path for chat files"""
    return f'chat_files/{instance.room.project.id}/{timezone.now().strftime("%Y/%m/%d")}/{filename}'


class ChatRoom(models.Model):
    """
    Chat room for each project - automatically created when project has 2+ members
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project = models.OneToOneField(Project, on_delete=models.CASCADE, related_name='chat_room')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Chat Room'
        verbose_name_plural = 'Chat Rooms'
    
    def __str__(self):
        return f"Chat: {self.project.name}"
    
    def get_member_count(self):
        return self.project.get_member_count()
    
    def can_access_chat(self, user):
        """Check if user can access this chat room"""
        return self.project.members.filter(id=user.id).exists()


class ChatMessage(models.Model):
    """
    Individual chat messages in a room
    """
    MESSAGE_TYPES = [
        ('TEXT', 'Text'),
        ('FILE', 'File'),
        ('SYSTEM', 'System'),  # For system messages like "User joined"
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    room = models.ForeignKey(ChatRoom, on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='chat_messages')
    message_type = models.CharField(max_length=10, choices=MESSAGE_TYPES, default='TEXT')
    content = models.TextField()
    
    # For replies/threading
    reply_to = models.ForeignKey('self', on_delete=models.SET_NULL, null=True, blank=True, related_name='replies')
    
    # For file attachments
    file_attachment = models.FileField(upload_to=chat_file_upload_path, null=True, blank=True)
    file_name = models.CharField(max_length=255, blank=True)
    file_size = models.PositiveIntegerField(null=True, blank=True)
    
    # For mentions
    mentions = models.ManyToManyField(settings.AUTH_USER_MODEL, blank=True, related_name='mentioned_in_messages')
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_edited = models.BooleanField(default=False)
    
    class Meta:
        ordering = ['created_at']
        verbose_name = 'Chat Message'
        verbose_name_plural = 'Chat Messages'
    
    def __str__(self):
        return f"{self.sender.get_full_name()}: {self.content[:50]}"
    
    def save(self, *args, **kwargs):
        # Set file metadata if file is attached
        if self.file_attachment:
            self.file_name = os.path.basename(self.file_attachment.name)
            if hasattr(self.file_attachment, 'size'):
                self.file_size = self.file_attachment.size
        super().save(*args, **kwargs)
    
    def get_file_extension(self):
        if self.file_attachment:
            return os.path.splitext(self.file_name)[1].lower()
        return None
    
    def is_image(self):
        image_extensions = ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp']
        return self.get_file_extension() in image_extensions
    
    def is_document(self):
        doc_extensions = ['.pdf', '.doc', '.docx', '.txt', '.rtf', '.odt']
        return self.get_file_extension() in doc_extensions


class ChatMessageRead(models.Model):
    """
    Track read status of messages for each user
    """
    message = models.ForeignKey(ChatMessage, on_delete=models.CASCADE, related_name='read_receipts')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='read_messages')
    read_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['message', 'user']
        verbose_name = 'Message Read Receipt'
        verbose_name_plural = 'Message Read Receipts'
    
    def __str__(self):
        return f"{self.user.get_full_name()} read message {self.message.id}"


class UserChatStatus(models.Model):
    """
    Track online/offline status of users in chat rooms
    """
    STATUS_CHOICES = [
        ('ONLINE', 'Online'),
        ('AWAY', 'Away'),
        ('OFFLINE', 'Offline'),
    ]
    
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='chat_status')
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='OFFLINE')
    last_seen = models.DateTimeField(auto_now=True)
    current_room = models.ForeignKey(ChatRoom, on_delete=models.SET_NULL, null=True, blank=True)
    
    class Meta:
        verbose_name = 'User Chat Status'
        verbose_name_plural = 'User Chat Statuses'
    
    def __str__(self):
        return f"{self.user.get_full_name()} - {self.status}"
    
    def is_online(self):
        # Consider user online if last seen within 5 minutes
        return (timezone.now() - self.last_seen).total_seconds() < 300
