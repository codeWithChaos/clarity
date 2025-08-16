from django.core.management.base import BaseCommand
from projects.models import Project
from django.contrib.auth import get_user_model
from django.db.models import Q

User = get_user_model()


class Command(BaseCommand):
    help = 'Debug project status values'

    def handle(self, *args, **options):
        self.stdout.write("=== Debug Project Status Values ===")
        
        # Check database values
        statuses = Project.objects.values_list('status', flat=True).distinct()
        self.stdout.write(f"Database status values: {list(statuses)}")
        
        # Check model choices
        self.stdout.write(f"Model STATUS_CHOICES: {Project.STATUS_CHOICES}")
        
        # Count by status
        for status in statuses:
            count = Project.objects.filter(status=status).count()
            self.stdout.write(f"Projects with status '{status}': {count}")
        
        # Test filtering with each choice
        self.stdout.write("\n=== Testing Filters ===")
        for value, label in Project.STATUS_CHOICES:
            count = Project.objects.filter(status=value).count()
            self.stdout.write(f"Filter status='{value}' ({label}): {count} projects")
            
        # Test user-specific filtering
        self.stdout.write("\n=== Testing User Access ===")
        users = User.objects.all()[:3]  # Test first 3 users
        for user in users:
            user_projects = Project.objects.filter(
                Q(owner=user) | Q(members=user)
            ).distinct()
            self.stdout.write(f"User '{user.username}' has access to {user_projects.count()} projects")
            
            # Test user-specific status filtering
            for value, label in [('ACTIVE', 'Active'), ('PLANNING', 'Planning')]:
                filtered = user_projects.filter(status=value)
                self.stdout.write(f"  - {label}: {filtered.count()} projects")
