from django.db import models
from django.conf import settings
from django.urls import reverse
import uuid


class Board(models.Model):
    """
    Kanban Board model - each project can have multiple boards
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project = models.ForeignKey('projects.Project', on_delete=models.CASCADE, related_name='boards')
    name = models.CharField(max_length=200, default='Main Board')
    description = models.TextField(blank=True)
    
    # Board configuration
    is_default = models.BooleanField(default=False)
    is_archived = models.BooleanField(default=False)
    
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['created_at']
        unique_together = ['project', 'name']
        verbose_name = 'Board'
        verbose_name_plural = 'Boards'
    
    def __str__(self):
        return f"{self.project.name} - {self.name}"
    
    def get_absolute_url(self):
        return reverse('kanban:board', kwargs={'board_id': self.id})


class Column(models.Model):
    """
    Kanban Column model for organizing tasks
    """
    COLUMN_TYPES = [
        ('TODO', 'To Do'),
        ('IN_PROGRESS', 'In Progress'),
        ('REVIEW', 'Review'),
        ('DONE', 'Done'),
        ('CUSTOM', 'Custom'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    board = models.ForeignKey(Board, on_delete=models.CASCADE, related_name='columns')
    name = models.CharField(max_length=100)
    column_type = models.CharField(max_length=15, choices=COLUMN_TYPES, default='CUSTOM')
    color = models.CharField(max_length=7, default='#3B82F6')  # Default blue
    
    # Column settings
    wip_limit = models.PositiveIntegerField(null=True, blank=True, help_text="Work In Progress limit")
    is_done_column = models.BooleanField(default=False, help_text="Mark tasks as completed when moved here")
    
    # Ordering
    order = models.PositiveIntegerField(default=0)
    
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['order', 'created_at']
        unique_together = ['board', 'name']
        verbose_name = 'Column'
        verbose_name_plural = 'Columns'
    
    def __str__(self):
        return f"{self.board.name} - {self.name}"
    
    def get_task_count(self):
        return self.tasks.count()
    
    def is_wip_limit_exceeded(self):
        if self.wip_limit:
            return self.get_task_count() > self.wip_limit
        return False


class Task(models.Model):
    """
    Task model for individual work items
    """
    PRIORITY_CHOICES = [
        ('LOWEST', 'Lowest'),
        ('LOW', 'Low'),
        ('MEDIUM', 'Medium'),
        ('HIGH', 'High'),
        ('HIGHEST', 'Highest'),
    ]
    
    STATUS_CHOICES = [
        ('OPEN', 'Open'),
        ('IN_PROGRESS', 'In Progress'),
        ('REVIEW', 'In Review'),
        ('COMPLETED', 'Completed'),
        ('CLOSED', 'Closed'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Basic task information
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    column = models.ForeignKey(Column, on_delete=models.CASCADE, related_name='tasks')
    
    # Task assignment and ownership
    assignee = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='assigned_tasks')
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='created_tasks')
    
    # Task properties
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES, default='MEDIUM')
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='OPEN')
    
    # Dates
    due_date = models.DateTimeField(null=True, blank=True)
    start_date = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    # Ordering within column
    order = models.PositiveIntegerField(default=0)
    
    # Estimation (story points or hours)
    story_points = models.PositiveIntegerField(null=True, blank=True)
    estimated_hours = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    
    # Task metadata
    tags = models.ManyToManyField('TaskTag', blank=True, related_name='tasks')
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['order', 'created_at']
        verbose_name = 'Task'
        verbose_name_plural = 'Tasks'
    
    def __str__(self):
        return self.title
    
    def get_absolute_url(self):
        return reverse('kanban:task_detail', kwargs={'task_id': self.id})
    
    def is_overdue(self):
        from django.utils import timezone
        if self.due_date and self.status != 'COMPLETED':
            return timezone.now() > self.due_date
        return False
    
    def get_priority_color(self):
        """Return color based on priority"""
        colors = {
            'LOWEST': '#64748B',
            'LOW': '#10B981',
            'MEDIUM': '#F59E0B',
            'HIGH': '#EF4444',
            'HIGHEST': '#DC2626',
        }
        return colors.get(self.priority, '#64748B')
    
    @property
    def project(self):
        return self.column.board.project


class TaskTag(models.Model):
    """
    Tags for categorizing tasks
    """
    name = models.CharField(max_length=50, unique=True)
    color = models.CharField(max_length=7, default='#6B7280')
    description = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['name']
        verbose_name = 'Task Tag'
        verbose_name_plural = 'Task Tags'
    
    def __str__(self):
        return self.name


class TaskComment(models.Model):
    """
    Comments on tasks for collaboration
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name='comments')
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    content = models.TextField()
    
    # Optional parent for threaded comments
    parent = models.ForeignKey('self', on_delete=models.CASCADE, null=True, blank=True, related_name='replies')
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['created_at']
        verbose_name = 'Task Comment'
        verbose_name_plural = 'Task Comments'
    
    def __str__(self):
        return f"Comment by {self.author.get_full_name()} on {self.task.title}"


class TaskAttachment(models.Model):
    """
    File attachments for tasks
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name='attachments')
    file = models.FileField(upload_to='task_attachments/')
    filename = models.CharField(max_length=255)
    file_size = models.PositiveIntegerField()  # in bytes
    content_type = models.CharField(max_length=100)
    
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-uploaded_at']
        verbose_name = 'Task Attachment'
        verbose_name_plural = 'Task Attachments'
    
    def __str__(self):
        return f"{self.filename} - {self.task.title}"
    
    def get_file_size_display(self):
        """Return human readable file size"""
        size = self.file_size
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size < 1024.0:
                return f"{size:.1f} {unit}"
            size /= 1024.0
        return f"{size:.1f} TB"


class TaskActivity(models.Model):
    """
    Activity log for tracking task changes
    """
    ACTION_CHOICES = [
        ('CREATED', 'Created'),
        ('UPDATED', 'Updated'),
        ('MOVED', 'Moved'),
        ('ASSIGNED', 'Assigned'),
        ('COMMENTED', 'Commented'),
        ('COMPLETED', 'Completed'),
        ('REOPENED', 'Reopened'),
        ('DELETED', 'Deleted'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name='activities')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    action = models.CharField(max_length=15, choices=ACTION_CHOICES)
    description = models.TextField()
    
    # Store old and new values for changes
    old_value = models.TextField(blank=True, null=True)
    new_value = models.TextField(blank=True, null=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Task Activity'
        verbose_name_plural = 'Task Activities'
    
    def __str__(self):
        return f"{self.user.get_full_name()} {self.action.lower()} {self.task.title}"
