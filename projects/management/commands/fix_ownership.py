from django.core.management.base import BaseCommand
from projects.models import Project
from django.contrib.auth import get_user_model

User = get_user_model()


class Command(BaseCommand):
    help = 'Fix project ownership assignments'

    def handle(self, *args, **options):
        self.stdout.write("=== Fixing Project Ownership ===")
        
        # Get the first user (usually admin or the main user)
        try:
            main_user = User.objects.first()
            if not main_user:
                self.stdout.write(self.style.ERROR("No users found"))
                return
                
            self.stdout.write(f"Assigning all projects to user: {main_user.username}")
            
            # Update all projects to be owned by the main user
            updated = Project.objects.update(owner=main_user)
            self.stdout.write(f"Updated {updated} projects")
            
            # Verify the fix
            user_projects = Project.objects.filter(owner=main_user).count()
            self.stdout.write(f"User {main_user.username} now owns {user_projects} projects")
            
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"Error: {e}"))
