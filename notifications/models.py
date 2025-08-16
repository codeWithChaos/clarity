from django.db import models
from django.conf import settings
from django.utils import timezone
from projects.models import Project
import uuid


class Notification(models.Model):
    """
    Model for storing user notifications
    """
    NOTIFICATION_TYPES = [
        ('PROJECT_DEADLINE_WARNING', 'Project Deadline Warning'),
        ('PROJECT_OVERDUE', 'Project Overdue'),
        ('PROJECT_DUE_TODAY', 'Project Due Today'),
        ('PROJECT_DUE_TOMORROW', 'Project Due Tomorrow'),
        ('PROJECT_DUE_WEEK', 'Project Due This Week'),
        ('TASK_ASSIGNED', 'Task Assigned'),
        ('PROJECT_INVITATION', 'Project Invitation'),
        ('GENERAL', 'General Notification'),
    ]
    
    PRIORITY_LEVELS = [
        ('LOW', 'Low'),
        ('MEDIUM', 'Medium'),
        ('HIGH', 'High'),
        ('URGENT', 'Urgent'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='notifications')
    project = models.ForeignKey(Project, on_delete=models.CASCADE, null=True, blank=True, related_name='notifications')
    
    notification_type = models.CharField(max_length=30, choices=NOTIFICATION_TYPES)
    priority = models.CharField(max_length=10, choices=PRIORITY_LEVELS, default='MEDIUM')
    
    title = models.CharField(max_length=200)
    message = models.TextField()
    
    is_read = models.BooleanField(default=False)
    is_email_sent = models.BooleanField(default=False)
    
    created_at = models.DateTimeField(auto_now_add=True)
    read_at = models.DateTimeField(null=True, blank=True)
    
    # Additional metadata
    action_url = models.URLField(null=True, blank=True)  # URL to take action
    expires_at = models.DateTimeField(null=True, blank=True)  # When notification expires
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'is_read']),
            models.Index(fields=['notification_type']),
            models.Index(fields=['created_at']),
        ]
    
    def __str__(self):
        return f"{self.user.get_full_name()} - {self.title}"
    
    def mark_as_read(self):
        """Mark notification as read"""
        if not self.is_read:
            self.is_read = True
            self.read_at = timezone.now()
            self.save()
    
    def is_expired(self):
        """Check if notification has expired"""
        if self.expires_at:
            return timezone.now() > self.expires_at
        return False


class DeadlineReminder(models.Model):
    """
    Model for tracking deadline reminder preferences and history
    """
    REMINDER_TYPES = [
        ('EMAIL', 'Email'),
        ('IN_APP', 'In-App Notification'),
        ('BOTH', 'Both Email and In-App'),
    ]
    
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='deadline_reminders')
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='deadline_reminders')
    
    # Reminder preferences
    reminder_type = models.CharField(max_length=10, choices=REMINDER_TYPES, default='BOTH')
    days_before = models.IntegerField(default=3)  # Days before deadline to send reminder
    
    # Tracking
    last_reminder_sent = models.DateTimeField(null=True, blank=True)
    reminder_count = models.IntegerField(default=0)
    
    # Preferences
    is_active = models.BooleanField(default=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ['user', 'project']
        indexes = [
            models.Index(fields=['project', 'is_active']),
            models.Index(fields=['last_reminder_sent']),
        ]
    
    def __str__(self):
        return f"{self.user.get_full_name()} - {self.project.name} reminder"
    
    def should_send_reminder(self):
        """Check if reminder should be sent based on project deadline and last sent time"""
        if not self.is_active or not self.project.due_date:
            return False
        
        from django.utils import timezone
        from datetime import timedelta
        
        today = timezone.now().date()
        days_until_due = (self.project.due_date - today).days
        
        # Send reminder if within the specified days before deadline
        if days_until_due <= self.days_before and days_until_due >= 0:
            # Check if we haven't sent a reminder in the last 24 hours
            if not self.last_reminder_sent:
                return True
            
            time_since_last = timezone.now() - self.last_reminder_sent
            return time_since_last >= timedelta(hours=24)
        
        return False
    
    def mark_reminder_sent(self):
        """Mark that a reminder was sent"""
        self.last_reminder_sent = timezone.now()
        self.reminder_count += 1
        self.save()


class EmailTemplate(models.Model):
    """
    Model for storing email templates for different notification types
    """
    name = models.CharField(max_length=100, unique=True)
    notification_type = models.CharField(max_length=30, choices=Notification.NOTIFICATION_TYPES)
    
    subject = models.CharField(max_length=200)
    html_template = models.TextField()
    text_template = models.TextField()
    
    is_active = models.BooleanField(default=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.name} - {self.get_notification_type_display()}"
