from django.db import models
from django.conf import settings
from django.urls import reverse
from django.utils.crypto import get_random_string
import uuid


def generate_invitation_token():
    """Generate a random token for invitation security"""
    return get_random_string(64)


class Project(models.Model):
    """
    Project model for managing different projects in Clarity
    """
    PRIORITY_CHOICES = [
        ('LOW', 'Low'),
        ('MEDIUM', 'Medium'),
        ('HIGH', 'High'),
        ('URGENT', 'Urgent'),
    ]
    
    STATUS_CHOICES = [
        ('PLANNING', 'Planning'),
        ('ACTIVE', 'Active'),
        ('ON_HOLD', 'On Hold'),
        ('COMPLETED', 'Completed'),
        ('ARCHIVED', 'Archived'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='owned_projects')
    members = models.ManyToManyField(settings.AUTH_USER_MODEL, through='ProjectMembership', related_name='projects')
    
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES, default='MEDIUM')
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='PLANNING')
    
    start_date = models.DateField(null=True, blank=True)
    due_date = models.DateField(null=True, blank=True)
    
    color = models.CharField(max_length=7, default='#2563EB')  # Hex color code
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Project'
        verbose_name_plural = 'Projects'
    
    def __str__(self):
        return self.name
    
    def get_absolute_url(self):
        return reverse('projects:detail', kwargs={'project_id': self.id})
    
    def get_member_count(self):
        return self.members.count()
    
    def is_overdue(self):
        from django.utils import timezone
        if self.due_date:
            return timezone.now().date() > self.due_date
        return False


class ProjectMembership(models.Model):
    """
    Through model for Project-User relationship with additional fields
    """
    ROLE_CHOICES = [
        ('OWNER', 'Owner'),
        ('ADMIN', 'Admin'),
        ('MEMBER', 'Member'),
        ('VIEWER', 'Viewer'),
    ]
    
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    project = models.ForeignKey(Project, on_delete=models.CASCADE)
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='MEMBER')
    
    # Permissions
    can_edit_project = models.BooleanField(default=False)
    can_manage_members = models.BooleanField(default=False)
    can_delete_tasks = models.BooleanField(default=False)
    can_create_columns = models.BooleanField(default=True)
    
    joined_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['user', 'project']
        verbose_name = 'Project Membership'
        verbose_name_plural = 'Project Memberships'
    
    def __str__(self):
        return f"{self.user.get_full_name()} - {self.project.name} ({self.role})"


class ProjectInvitation(models.Model):
    """
    Model for handling project invitations
    """
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('ACCEPTED', 'Accepted'),
        ('DECLINED', 'Declined'),
        ('EXPIRED', 'Expired'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='invitations')
    invited_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='sent_invitations')
    email = models.EmailField()
    role = models.CharField(max_length=10, choices=ProjectMembership.ROLE_CHOICES, default='MEMBER')
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='PENDING')
    message = models.TextField(blank=True)
    token = models.CharField(max_length=64, default=generate_invitation_token)
    
    created_at = models.DateTimeField(auto_now_add=True)
    responded_at = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateTimeField()
    
    class Meta:
        unique_together = ['project', 'email']
        verbose_name = 'Project Invitation'
        verbose_name_plural = 'Project Invitations'
    
    def __str__(self):
        return f"Invitation to {self.email} for {self.project.name}"
    
    def is_expired(self):
        from django.utils import timezone
        return timezone.now() > self.expires_at
    
    def get_accept_url(self):
        from django.urls import reverse
        return reverse('projects:accept_invitation', kwargs={'invitation_id': self.id})
    
    def get_decline_url(self):
        from django.urls import reverse
        return reverse('projects:decline_invitation', kwargs={'invitation_id': self.id})
    
    def can_be_accepted(self):
        return self.status == 'PENDING' and not self.is_expired()
