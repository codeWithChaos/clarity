from django.core.management.base import BaseCommand
from django.utils import timezone
from notifications.services import NotificationService
from notifications.models import DeadlineReminder
from projects.models import Project, ProjectMembership
import logging

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Send deadline reminders for projects that are due soon'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be done without actually sending notifications',
        )
        parser.add_argument(
            '--force',
            action='store_true',
            help='Force send reminders even if already sent today',
        )
        parser.add_argument(
            '--project-id',
            type=str,
            help='Send reminders for a specific project ID only',
        )
        parser.add_argument(
            '--days-ahead',
            type=int,
            default=7,
            help='Check for deadlines this many days ahead (default: 7)',
        )

    def handle(self, *args, **options):
        self.stdout.write(
            self.style.SUCCESS('🔔 Starting deadline reminder process...')
        )
        
        dry_run = options['dry_run']
        force = options['force']
        project_id = options['project_id']
        days_ahead = options['days_ahead']
        
        if dry_run:
            self.stdout.write(
                self.style.WARNING('🔍 DRY RUN MODE - No notifications will be sent')
            )
        
        try:
            # Process reminders
            if project_id:
                processed, errors = self.process_project_reminders(
                    project_id, dry_run, force
                )
            else:
                processed, errors = self.process_all_reminders(
                    dry_run, force, days_ahead
                )
            
            # Report results
            self.stdout.write(
                self.style.SUCCESS(
                    f'✅ Processed {processed} reminders'
                )
            )
            
            if errors > 0:
                self.stdout.write(
                    self.style.ERROR(
                        f'❌ {errors} errors occurred'
                    )
                )
            
            # Create missing deadline reminders
            if not project_id:
                created = self.create_missing_reminders(dry_run)
                if created > 0:
                    self.stdout.write(
                        self.style.SUCCESS(
                            f'➕ Created {created} new deadline reminder preferences'
                        )
                    )
        
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'💥 Fatal error: {str(e)}')
            )
            logger.error(f"Deadline reminder command failed: {str(e)}")
            return
        
        self.stdout.write(
            self.style.SUCCESS('🎉 Deadline reminder process completed!')
        )

    def process_all_reminders(self, dry_run=False, force=False, days_ahead=7):
        """Process all deadline reminders"""
        processed_count = 0
        error_count = 0
        
        # Get projects with due dates within the specified range
        today = timezone.now().date()
        max_date = today + timezone.timedelta(days=days_ahead)
        
        projects = Project.objects.filter(
            due_date__gte=today,
            due_date__lte=max_date
        ).exclude(status__in=['COMPLETED', 'ARCHIVED'])
        
        self.stdout.write(f"📋 Found {projects.count()} projects with upcoming deadlines")
        
        for project in projects:
            try:
                project_processed, project_errors = self.process_project_reminders(
                    str(project.id), dry_run, force
                )
                processed_count += project_processed
                error_count += project_errors
                
            except Exception as e:
                error_count += 1
                logger.error(f"Error processing project {project.id}: {str(e)}")
                self.stdout.write(
                    self.style.ERROR(f"❌ Error processing {project.name}: {str(e)}")
                )
        
        # Also process overdue projects
        overdue_projects = Project.objects.filter(
            due_date__lt=today
        ).exclude(status__in=['COMPLETED', 'ARCHIVED'])
        
        if overdue_projects.exists():
            self.stdout.write(f"🚨 Found {overdue_projects.count()} overdue projects")
            
            for project in overdue_projects:
                try:
                    project_processed, project_errors = self.process_project_reminders(
                        str(project.id), dry_run, force
                    )
                    processed_count += project_processed
                    error_count += project_errors
                    
                except Exception as e:
                    error_count += 1
                    logger.error(f"Error processing overdue project {project.id}: {str(e)}")
        
        return processed_count, error_count

    def process_project_reminders(self, project_id, dry_run=False, force=False):
        """Process reminders for a specific project"""
        try:
            project = Project.objects.get(id=project_id)
        except Project.DoesNotExist:
            self.stdout.write(
                self.style.ERROR(f"❌ Project with ID {project_id} not found")
            )
            return 0, 1
        
        if not project.due_date:
            self.stdout.write(
                self.style.WARNING(f"⚠️ Project '{project.name}' has no due date")
            )
            return 0, 0
        
        self.stdout.write(f"📂 Processing project: {project.name}")
        
        # Get all reminders for this project
        reminders = DeadlineReminder.objects.filter(
            project=project,
            is_active=True
        ).select_related('user')
        
        processed_count = 0
        error_count = 0
        
        for reminder in reminders:
            try:
                should_send = reminder.should_send_reminder()
                
                if force:
                    should_send = True
                    self.stdout.write(f"🔄 Force sending reminder to {reminder.user.email}")
                
                if should_send:
                    if dry_run:
                        self.stdout.write(
                            f"📧 Would send reminder to {reminder.user.email} "
                            f"({reminder.get_reminder_type_display()})"
                        )
                        processed_count += 1
                    else:
                        success = NotificationService.send_deadline_reminder(
                            user=reminder.user,
                            project=project,
                            reminder_type=reminder.reminder_type
                        )
                        
                        if success:
                            reminder.mark_reminder_sent()
                            processed_count += 1
                            self.stdout.write(
                                f"✅ Sent reminder to {reminder.user.email}"
                            )
                        else:
                            error_count += 1
                            self.stdout.write(
                                self.style.ERROR(
                                    f"❌ Failed to send reminder to {reminder.user.email}"
                                )
                            )
                else:
                    self.stdout.write(
                        f"⏭️ Skipping {reminder.user.email} (not due yet or recently sent)"
                    )
            
            except Exception as e:
                error_count += 1
                logger.error(f"Error processing reminder {reminder.id}: {str(e)}")
                self.stdout.write(
                    self.style.ERROR(
                        f"❌ Error processing reminder for {reminder.user.email}: {str(e)}"
                    )
                )
        
        return processed_count, error_count

    def create_missing_reminders(self, dry_run=False):
        """Create deadline reminders for projects that don't have them"""
        created_count = 0
        
        # Get projects with due dates that don't have reminders for all members
        projects = Project.objects.filter(
            due_date__isnull=False
        ).exclude(status__in=['COMPLETED', 'ARCHIVED'])
        
        for project in projects:
            # Get all project members
            memberships = ProjectMembership.objects.filter(project=project)
            
            for membership in memberships:
                # Check if reminder already exists
                reminder_exists = DeadlineReminder.objects.filter(
                    user=membership.user,
                    project=project
                ).exists()
                
                if not reminder_exists:
                    if dry_run:
                        self.stdout.write(
                            f"📝 Would create reminder for {membership.user.email} - {project.name}"
                        )
                        created_count += 1
                    else:
                        DeadlineReminder.objects.create(
                            user=membership.user,
                            project=project,
                            reminder_type='BOTH',
                            days_before=3,
                            is_active=True
                        )
                        created_count += 1
                        self.stdout.write(
                            f"➕ Created reminder for {membership.user.email} - {project.name}"
                        )
        
        return created_count
