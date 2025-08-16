from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from notifications.services import NotificationService
from projects.models import Project
from authentication.models import CustomUser


class Command(BaseCommand):
    help = 'Test deadline reminder email by creating a test project with a near deadline'

    def add_arguments(self, parser):
        parser.add_argument(
            '--email',
            type=str,
            help='Email address to send test reminder to',
            default='admin@clarity.com'
        )
        parser.add_argument(
            '--days',
            type=int,
            help='Days until deadline (can be negative for overdue)',
            default=1
        )

    def handle(self, *args, **options):
        email = options['email']
        days = options['days']
        
        self.stdout.write(f"🧪 Testing deadline reminder email...")
        self.stdout.write(f"📧 Email: {email}")
        self.stdout.write(f"📅 Days until deadline: {days}")
        
        try:
            # Get or create user
            try:
                user = CustomUser.objects.get(email=email)
                self.stdout.write(f"👤 Found user: {user.get_full_name()}")
            except CustomUser.DoesNotExist:
                self.stdout.write(
                    self.style.ERROR(f"❌ User with email {email} not found")
                )
                return
            
            # Create a test project with the specified deadline
            due_date = timezone.now().date() + timedelta(days=days)
            
            # Find an existing project or create one
            test_project = Project.objects.filter(
                name__icontains='test'
            ).first()
            
            if not test_project:
                # Create a simple test project
                test_project = Project.objects.create(
                    name='Test Deadline Project',
                    description='This is a test project for deadline reminder testing.',
                    owner=user,
                    due_date=due_date,
                    priority='HIGH',
                    status='ACTIVE'
                )
                self.stdout.write(f"➕ Created test project: {test_project.name}")
            else:
                # Update existing project deadline
                test_project.due_date = due_date
                test_project.save()
                self.stdout.write(f"📝 Updated test project deadline: {test_project.name}")
            
            # Send test reminder
            self.stdout.write(f"📤 Sending test reminder...")
            
            success = NotificationService.send_deadline_reminder(
                user=user,
                project=test_project,
                reminder_type='BOTH'  # Send both email and in-app notification
            )
            
            if success:
                self.stdout.write(
                    self.style.SUCCESS(f"✅ Test reminder sent successfully!")
                )
                self.stdout.write(f"📬 Check the console output for the email content")
                self.stdout.write(f"🔗 Project URL: /projects/{test_project.id}/")
            else:
                self.stdout.write(
                    self.style.ERROR(f"❌ Failed to send test reminder")
                )
                
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f"💥 Error: {str(e)}")
            )
