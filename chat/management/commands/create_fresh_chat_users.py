from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from projects.models import Project, ProjectMembership
from chat.models import ChatRoom, ChatMessage
from django.utils import timezone
import random

User = get_user_model()


class Command(BaseCommand):
    help = 'Create fresh test users with email login for chat functionality'

    def handle(self, *args, **options):
        self.stdout.write('Creating fresh test users for chat...')
        
        # Delete existing test users if they exist
        User.objects.filter(email__in=[
            'alice.johnson@clarity.test',
            'bob.smith@clarity.test', 
            'charlie.brown@clarity.test'
        ]).delete()
        
        # Create fresh test users with unique emails and usernames
        user1 = User.objects.create_user(
            email='alice.johnson@clarity.test',
            username=f'alice_{random.randint(1000, 9999)}',
            password='chattest123',
            first_name='Alice',
            last_name='Johnson'
        )
        self.stdout.write(f'Created user: {user1.email}')
        
        user2 = User.objects.create_user(
            email='bob.smith@clarity.test',
            username=f'bob_{random.randint(1000, 9999)}',
            password='chattest123',
            first_name='Bob',
            last_name='Smith'
        )
        self.stdout.write(f'Created user: {user2.email}')
        
        user3 = User.objects.create_user(
            email='charlie.brown@clarity.test',
            username=f'charlie_{random.randint(1000, 9999)}',
            password='chattest123',
            first_name='Charlie',
            last_name='Brown'
        )
        self.stdout.write(f'Created user: {user3.email}')
        
        # Create a test project with multiple members
        project = Project.objects.create(
            name='Chat Demo Project',
            description='A test project to demonstrate real-time chat functionality',
            owner=user1,
            color='#16A085',
            status='ACTIVE'
        )
        self.stdout.write(f'Created project: {project.name}')
        
        # Add members to the project
        ProjectMembership.objects.create(
            user=user1,
            project=project,
            role='OWNER',
            can_edit_project=True,
            can_manage_members=True,
            can_delete_tasks=True,
            can_create_columns=True
        )
        
        ProjectMembership.objects.create(
            user=user2,
            project=project,
            role='ADMIN',
            can_edit_project=False,
            can_manage_members=True,
            can_delete_tasks=True,
            can_create_columns=True
        )
        
        ProjectMembership.objects.create(
            user=user3,
            project=project,
            role='MEMBER',
            can_edit_project=False,
            can_manage_members=False,
            can_delete_tasks=False,
            can_create_columns=True
        )
        
        self.stdout.write(f'Added {project.get_member_count()} members to project')
        
        # Create chat room (should be created automatically by signals)
        chat_room, created = ChatRoom.objects.get_or_create(
            project=project,
            defaults={'is_active': True}
        )
        if created:
            self.stdout.write(f'Created chat room for project: {project.name}')
        
        # Create some sample messages
        sample_messages = [
            (user1, "Welcome everyone to our Chat Demo Project! 🚀"),
            (user2, "Thanks Alice! This chat integration looks fantastic."),
            (user3, "I agree! Having chat right in our project management tool is game-changing."),
            (user1, "Let's test some features - Bob, can you try uploading a file?"),
            (user2, "@alice Sure! I'll also test the reply functionality."),
            (user3, "Should we create some tasks on the kanban board while we're at it?"),
            (user1, "Great idea Charlie! This will help us test the full workflow."),
            (user2, "Perfect! I love how seamlessly this integrates with our project management. 👍"),
        ]
        
        for sender, content in sample_messages:
            ChatMessage.objects.create(
                room=chat_room,
                sender=sender,
                content=content,
                message_type='TEXT',
                created_at=timezone.now()
            )
            self.stdout.write(f'Created message from {sender.first_name}')
        
        # Create a single-member project to test chat unavailability
        solo_project = Project.objects.create(
            name='Personal Project',
            description='A solo project (chat not available)',
            owner=user1,
            color='#E67E22',
            status='ACTIVE'
        )
        self.stdout.write(f'Created solo project: {solo_project.name}')
        
        self.stdout.write(
            self.style.SUCCESS(
                '\n' + '='*60 +
                '\n🎉 CHAT TEST DATA CREATED SUCCESSFULLY! 🎉\n' +
                '='*60 + 
                '\n\nLogin credentials (EMAIL + PASSWORD):\n' +
                '━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n'
                f'👤 Project Owner: {user1.email} / chattest123\n'
                f'👤 Project Admin:  {user2.email} / chattest123\n'
                f'👤 Project Member: {user3.email} / chattest123\n\n'
                'Projects available:\n'
                '━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n'
                f'💬 {project.name} (3 members - CHAT ENABLED)\n'
                f'📋 {solo_project.name} (1 member - chat unavailable)\n\n'
                'How to test:\n'
                '━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n'
                '1. Go to: http://127.0.0.1:8000/auth/login/\n'
                '2. Login with any email above + password: chattest123\n'
                '3. Navigate to "Chat Demo Project"\n'
                '4. Click the green "Chat" button\n'
                '5. Open another browser/incognito and login as different user\n'
                '6. Test real-time messaging! 🚀\n' +
                '='*60
            )
        )
