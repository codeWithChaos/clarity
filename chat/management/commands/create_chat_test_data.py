from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from projects.models import Project, ProjectMembership
from chat.models import ChatRoom, ChatMessage
from django.utils import timezone

User = get_user_model()


class Command(BaseCommand):
    help = 'Create test data for chat functionality'

    def handle(self, *args, **options):
        self.stdout.write('Creating test data for chat...')
        
        # Get or create test users with proper email addresses
        user1, created = User.objects.get_or_create(
            email='alice@clarity.com',
            defaults={
                'username': 'alice',
                'first_name': 'Alice',
                'last_name': 'Johnson'
            }
        )
        if created:
            user1.set_password('chattest123')
            user1.save()
            self.stdout.write(f'Created user: {user1.email}')
        
        user2, created = User.objects.get_or_create(
            email='bob@clarity.com',
            defaults={
                'username': 'bob',
                'first_name': 'Bob',
                'last_name': 'Smith'
            }
        )
        if created:
            user2.set_password('chattest123')
            user2.save()
            self.stdout.write(f'Created user: {user2.email}')
        
        user3, created = User.objects.get_or_create(
            email='charlie@clarity.com',
            defaults={
                'username': 'charlie',
                'first_name': 'Charlie',
                'last_name': 'Brown'
            }
        )
        if created:
            user3.set_password('chattest123')
            user3.save()
            self.stdout.write(f'Created user: {user3.email}')
        
        # Create a test project with multiple members
        project, created = Project.objects.get_or_create(
            name='Team Collaboration Project',
            defaults={
                'description': 'A test project to demonstrate chat functionality',
                'owner': user1,
                'color': '#2C3E50',
                'status': 'ACTIVE'
            }
        )
        if created:
            self.stdout.write(f'Created project: {project.name}')
        
        # Add members to the project
        membership1, created = ProjectMembership.objects.get_or_create(
            user=user1,
            project=project,
            defaults={
                'role': 'OWNER',
                'can_edit_project': True,
                'can_manage_members': True,
                'can_delete_tasks': True,
                'can_create_columns': True
            }
        )
        
        membership2, created = ProjectMembership.objects.get_or_create(
            user=user2,
            project=project,
            defaults={
                'role': 'ADMIN',
                'can_edit_project': False,
                'can_manage_members': True,
                'can_delete_tasks': True,
                'can_create_columns': True
            }
        )
        
        membership3, created = ProjectMembership.objects.get_or_create(
            user=user3,
            project=project,
            defaults={
                'role': 'MEMBER',
                'can_edit_project': False,
                'can_manage_members': False,
                'can_delete_tasks': False,
                'can_create_columns': True
            }
        )
        
        self.stdout.write(f'Added {project.get_member_count()} members to project')
        
        # Create or get chat room (should be created automatically by signals)
        chat_room, created = ChatRoom.objects.get_or_create(
            project=project,
            defaults={'is_active': True}
        )
        if created:
            self.stdout.write(f'Created chat room for project: {project.name}')
        else:
            self.stdout.write(f'Chat room already exists for project: {project.name}')
        
        # Create some sample messages
        sample_messages = [
            (user1, "Hey everyone! Welcome to our project chat! 🎉"),
            (user2, "Thanks Alice! This is going to make collaboration so much easier."),
            (user3, "Absolutely! I love how integrated this is with our kanban board."),
            (user1, "Bob, can you check the requirements document I shared?"),
            (user2, "@alice Sure thing! I'll review it today and get back to you."),
            (user3, "Should we schedule a quick standup meeting for tomorrow?"),
            (user1, "Good idea Charlie. How about 9 AM EST?"),
            (user2, "Works for me! I'll send out calendar invites."),
            (user3, "Perfect! Looking forward to it. 👍"),
        ]
        
        for sender, content in sample_messages:
            message, created = ChatMessage.objects.get_or_create(
                room=chat_room,
                sender=sender,
                content=content,
                defaults={
                    'message_type': 'TEXT',
                    'created_at': timezone.now()
                }
            )
            if created:
                self.stdout.write(f'Created message from {sender.first_name}')
        
        # Create a single-member project to test chat unavailability
        solo_project, created = Project.objects.get_or_create(
            name='Solo Project',
            defaults={
                'description': 'A project with only one member (no chat)',
                'owner': user1,
                'color': '#E67E22',
                'status': 'ACTIVE'
            }
        )
        if created:
            self.stdout.write(f'Created solo project: {solo_project.name}')
        
        self.stdout.write(
            self.style.SUCCESS(
                '\nTest data created successfully!\n'
                'You can now test the chat functionality with the following users:\n'
                '- alice@clarity.com / chattest123 (Project Owner)\n'
                '- bob@clarity.com / chattest123 (Project Admin)\n'
                '- charlie@clarity.com / chattest123 (Project Member)\n\n'
                'Projects created:\n'
                f'- {project.name} (with chat enabled)\n'
                f'- {solo_project.name} (chat unavailable)\n\n'
                'Login at: http://127.0.0.1:8000/auth/login/\n'
            )
        )
