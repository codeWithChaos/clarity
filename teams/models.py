from django.db import models
from django.conf import settings
from django.urls import reverse
import uuid


class Team(models.Model):
    """
    Standalone Team model for organizing users across multiple projects
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    
    # Team settings
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='owned_teams')
    members = models.ManyToManyField(settings.AUTH_USER_MODEL, through='TeamMembership', related_name='teams')
    
    # Team configuration
    is_public = models.BooleanField(default=False, help_text="Allow anyone to join")
    max_members = models.PositiveIntegerField(null=True, blank=True, help_text="Maximum number of members")
    
    # Team branding
    color = models.CharField(max_length=7, default='#2563EB')
    avatar = models.ImageField(upload_to='teams/avatars/', null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['name']
        verbose_name = 'Team'
        verbose_name_plural = 'Teams'
    
    def __str__(self):
        return self.name
    
    def get_absolute_url(self):
        return reverse('teams:detail', kwargs={'team_id': self.id})
    
    def get_member_count(self):
        return self.members.count()
    
    def can_add_members(self):
        if self.max_members:
            return self.get_member_count() < self.max_members
        return True


class TeamMembership(models.Model):
    """
    Through model for Team-User relationship
    """
    ROLE_CHOICES = [
        ('OWNER', 'Owner'),
        ('ADMIN', 'Admin'),
        ('MEMBER', 'Member'),
    ]
    
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    team = models.ForeignKey(Team, on_delete=models.CASCADE, related_name='team_memberships')
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='MEMBER')
    
    # Permissions
    can_invite_members = models.BooleanField(default=False)
    can_manage_projects = models.BooleanField(default=False)
    can_edit_team = models.BooleanField(default=False)
    
    joined_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['user', 'team']
        verbose_name = 'Team Membership'
        verbose_name_plural = 'Team Memberships'
    
    def __str__(self):
        return f"{self.user.get_full_name()} - {self.team.name} ({self.role})"


class TeamInvitation(models.Model):
    """
    Model for handling team invitations
    """
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('ACCEPTED', 'Accepted'),
        ('DECLINED', 'Declined'),
        ('EXPIRED', 'Expired'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    team = models.ForeignKey(Team, on_delete=models.CASCADE, related_name='invitations')
    invited_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='sent_team_invitations')
    email = models.EmailField()
    role = models.CharField(max_length=10, choices=TeamMembership.ROLE_CHOICES, default='MEMBER')
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='PENDING')
    message = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    responded_at = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateTimeField()
    
    class Meta:
        unique_together = ['team', 'email']
        verbose_name = 'Team Invitation'
        verbose_name_plural = 'Team Invitations'
    
    def __str__(self):
        return f"Invitation to {self.email} for {self.team.name}"
    
    def is_expired(self):
        from django.utils import timezone
        return timezone.now() > self.expires_at


class TeamProject(models.Model):
    """
    Through model for Team-Project relationship
    """
    team = models.ForeignKey(Team, on_delete=models.CASCADE)
    project = models.ForeignKey('projects.Project', on_delete=models.CASCADE)
    assigned_at = models.DateTimeField(auto_now_add=True)
    assigned_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    
    class Meta:
        unique_together = ['team', 'project']
        verbose_name = 'Team Project Assignment'
        verbose_name_plural = 'Team Project Assignments'
    
    def __str__(self):
        return f"{self.team.name} → {self.project.name}"
