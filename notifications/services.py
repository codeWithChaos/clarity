from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.conf import settings
from django.utils import timezone
from django.urls import reverse
from datetime import timedelta, date
from .models import Notification, DeadlineReminder, EmailTemplate
from projects.models import Project, ProjectMembership
import logging

logger = logging.getLogger(__name__)


class NotificationService:
    """
    Service class for handling all notification operations
    """
    
    @staticmethod
    def create_notification(user, notification_type, title, message, project=None, 
                          priority='MEDIUM', action_url=None, expires_at=None):
        """Create a new notification"""
        notification = Notification.objects.create(
            user=user,
            project=project,
            notification_type=notification_type,
            priority=priority,
            title=title,
            message=message,
            action_url=action_url,
            expires_at=expires_at
        )
        return notification
    
    @staticmethod
    def send_email_notification(user, subject, message, html_message=None):
        """Send email notification to user"""
        try:
            send_mail(
                subject=subject,
                message=message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                html_message=html_message,
                fail_silently=False,
            )
            return True
        except Exception as e:
            logger.error(f"Failed to send email to {user.email}: {str(e)}")
            return False
    
    @staticmethod
    def get_project_deadline_context(project, user):
        """Get context data for project deadline notifications"""
        today = timezone.now().date()
        days_until_due = (project.due_date - today).days if project.due_date else None
        
        context = {
            'user': user,
            'project': project,
            'due_date': project.due_date,
            'days_until_due': days_until_due,
            'is_overdue': project.is_overdue(),
            'project_url': reverse('projects:detail', kwargs={'project_id': project.id}),
            'site_name': 'Clarity Project Management',
        }
        return context
    
    @classmethod
    def send_deadline_reminder(cls, user, project, reminder_type='BOTH'):
        """Send deadline reminder for a specific project"""
        context = cls.get_project_deadline_context(project, user)
        days_until_due = context['days_until_due']
        
        # Determine notification type and priority based on days until due
        if project.is_overdue():
            notification_type = 'PROJECT_OVERDUE'
            priority = 'URGENT'
            title = f"🚨 Project Overdue: {project.name}"
            message = f"Project '{project.name}' was due on {project.due_date.strftime('%B %d, %Y')} and is now overdue!"
        elif days_until_due == 0:
            notification_type = 'PROJECT_DUE_TODAY'
            priority = 'HIGH'
            title = f"⏰ Project Due Today: {project.name}"
            message = f"Project '{project.name}' is due today! Don't forget to complete your tasks."
        elif days_until_due == 1:
            notification_type = 'PROJECT_DUE_TOMORROW'
            priority = 'HIGH'
            title = f"📅 Project Due Tomorrow: {project.name}"
            message = f"Project '{project.name}' is due tomorrow ({project.due_date.strftime('%B %d, %Y')}). Time to wrap up!"
        elif days_until_due <= 7:
            notification_type = 'PROJECT_DUE_WEEK'
            priority = 'MEDIUM'
            title = f"📋 Project Due This Week: {project.name}"
            message = f"Project '{project.name}' is due in {days_until_due} days ({project.due_date.strftime('%B %d, %Y')})."
        else:
            notification_type = 'PROJECT_DEADLINE_WARNING'
            priority = 'MEDIUM'
            title = f"⚠️ Upcoming Deadline: {project.name}"
            message = f"Project '{project.name}' is due in {days_until_due} days ({project.due_date.strftime('%B %d, %Y')})."
        
        # Create in-app notification
        if reminder_type in ['IN_APP', 'BOTH']:
            notification = cls.create_notification(
                user=user,
                notification_type=notification_type,
                title=title,
                message=message,
                project=project,
                priority=priority,
                action_url=context['project_url'],
                expires_at=timezone.now() + timedelta(days=7)  # Expire after 7 days
            )
            logger.info(f"Created in-app notification for {user.email} - {project.name}")
        
        # Send email notification
        if reminder_type in ['EMAIL', 'BOTH']:
            email_sent = cls.send_project_deadline_email(user, project, context, notification_type)
            if email_sent:
                logger.info(f"Sent deadline email to {user.email} for project {project.name}")
        
        return True
    
    @classmethod
    def send_project_deadline_email(cls, user, project, context, notification_type):
        """Send email for project deadline"""
        try:
            # Render email templates
            subject = cls.get_email_subject(notification_type, context)
            html_message = render_to_string('notifications/emails/deadline_reminder.html', context)
            text_message = render_to_string('notifications/emails/deadline_reminder.txt', context)
            
            return cls.send_email_notification(
                user=user,
                subject=subject,
                message=text_message,
                html_message=html_message
            )
        except Exception as e:
            logger.error(f"Failed to send deadline email: {str(e)}")
            return False
    
    @staticmethod
    def get_email_subject(notification_type, context):
        """Get email subject based on notification type"""
        project_name = context['project'].name
        days_until_due = context['days_until_due']
        
        subjects = {
            'PROJECT_OVERDUE': f"🚨 URGENT: {project_name} is Overdue!",
            'PROJECT_DUE_TODAY': f"⏰ {project_name} is Due Today!",
            'PROJECT_DUE_TOMORROW': f"📅 {project_name} is Due Tomorrow",
            'PROJECT_DUE_WEEK': f"📋 {project_name} is Due in {days_until_due} Days",
            'PROJECT_DEADLINE_WARNING': f"⚠️ {project_name} Deadline Reminder",
        }
        
        return subjects.get(notification_type, f"Deadline Reminder: {project_name}")
    
    @classmethod
    def process_all_deadline_reminders(cls):
        """Process all deadline reminders that need to be sent"""
        processed_count = 0
        error_count = 0
        
        # Get all active deadline reminders
        reminders = DeadlineReminder.objects.filter(is_active=True).select_related('user', 'project')
        
        for reminder in reminders:
            try:
                if reminder.should_send_reminder():
                    success = cls.send_deadline_reminder(
                        user=reminder.user,
                        project=reminder.project,
                        reminder_type=reminder.reminder_type
                    )
                    
                    if success:
                        reminder.mark_reminder_sent()
                        processed_count += 1
                        logger.info(f"Sent reminder for {reminder.user.email} - {reminder.project.name}")
                    else:
                        error_count += 1
                        logger.error(f"Failed to send reminder for {reminder.user.email} - {reminder.project.name}")
            
            except Exception as e:
                error_count += 1
                logger.error(f"Error processing reminder {reminder.id}: {str(e)}")
        
        logger.info(f"Processed {processed_count} deadline reminders, {error_count} errors")
        return processed_count, error_count
    
    @classmethod
    def create_deadline_reminders_for_project(cls, project):
        """Create deadline reminders for all members of a project"""
        if not project.due_date:
            return
        
        # Get all project members
        memberships = ProjectMembership.objects.filter(project=project).select_related('user')
        
        for membership in memberships:
            reminder, created = DeadlineReminder.objects.get_or_create(
                user=membership.user,
                project=project,
                defaults={
                    'reminder_type': 'BOTH',
                    'days_before': getattr(settings, 'NOTIFICATION_SETTINGS', {}).get('DEFAULT_REMINDER_DAYS', 3),
                    'is_active': True,
                }
            )
            
            if created:
                logger.info(f"Created deadline reminder for {membership.user.email} - {project.name}")
    
    @classmethod
    def get_user_notifications(cls, user, limit=10, unread_only=False):
        """Get notifications for a user"""
        notifications = Notification.objects.filter(user=user)
        
        if unread_only:
            notifications = notifications.filter(is_read=False)
        
        return notifications[:limit]
    
    @classmethod
    def mark_notification_as_read(cls, notification_id, user):
        """Mark a notification as read"""
        try:
            notification = Notification.objects.get(id=notification_id, user=user)
            notification.mark_as_read()
            return True
        except Notification.DoesNotExist:
            return False
    
    @classmethod
    def get_unread_count(cls, user):
        """Get count of unread notifications for user"""
        return Notification.objects.filter(user=user, is_read=False).count()
