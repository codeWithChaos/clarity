from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import timedelta
from projects.models import Project, ProjectMembership
from kanban.models import Board, Column, Task, TaskTag
from teams.models import Team, TeamMembership, TeamProject
import random

User = get_user_model()

class Command(BaseCommand):
    help = 'Create sample data for Clarity demo'

    def add_arguments(self, parser):
        parser.add_argument(
            '--reset',
            action='store_true',
            help='Delete existing data before creating new sample data',
        )

    def handle(self, *args, **options):
        if options['reset']:
            self.stdout.write('Deleting existing data...')
            Task.objects.all().delete()
            Column.objects.all().delete()
            Board.objects.all().delete()
            ProjectMembership.objects.all().delete()
            Project.objects.all().delete()
            User.objects.filter(is_superuser=False).delete()

        self.stdout.write('Creating sample users...')
        users = self.create_users()
        
        self.stdout.write('Creating sample teams...')
        teams = self.create_teams(users)
        
        self.stdout.write('Creating sample projects...')
        projects = self.create_projects(users)
        
        self.stdout.write('Assigning teams to projects...')
        self.assign_teams_to_projects(teams, projects)
        
        self.stdout.write('Creating sample boards and tasks...')
        self.create_boards_and_tasks(projects, users, teams)
        
        self.stdout.write(
            self.style.SUCCESS('Successfully created sample data!')
        )
        self.stdout.write('You can now login with any of these users:')
        for user in users:
            self.stdout.write(f'  - Email: {user.email}, Password: demo123')

    def create_users(self):
        users_data = [
            {
                'email': 'alice@clarity.com',
                'username': 'alice',
                'first_name': 'Alice',
                'last_name': 'Johnson',
                'bio': 'Frontend Developer with expertise in React and Vue.js'
            },
            {
                'email': 'bob@clarity.com',
                'username': 'bob',
                'first_name': 'Bob',
                'last_name': 'Smith',
                'bio': 'Backend Developer specializing in Django and Node.js'
            },
            {
                'email': 'carol@clarity.com',
                'username': 'carol',
                'first_name': 'Carol',
                'last_name': 'Williams',
                'bio': 'UX/UI Designer with a passion for user-centered design'
            },
            {
                'email': 'david@clarity.com',
                'username': 'david',
                'first_name': 'David',
                'last_name': 'Brown',
                'bio': 'Project Manager with 5+ years of experience in Agile methodologies'
            },
            {
                'email': 'eva@clarity.com',
                'username': 'eva',
                'first_name': 'Eva',
                'last_name': 'Davis',
                'bio': 'DevOps Engineer focused on CI/CD and cloud infrastructure'
            }
        ]

        users = []
        for user_data in users_data:
            user, created = User.objects.get_or_create(
                email=user_data['email'],
                defaults={
                    'username': user_data['username'],
                    'first_name': user_data['first_name'],
                    'last_name': user_data['last_name'],
                    'bio': user_data['bio'],
                    'is_active': True,
                }
            )
            if created:
                user.set_password('demo123')
                user.save()
            users.append(user)

        return users

    def create_teams(self, users):
        teams_data = [
            {
                'name': 'Frontend Development Team',
                'description': 'Responsible for user interface design and implementation using modern JavaScript frameworks.',
                'owner': users[0],  # Alice
                'is_public': True,
                'color': '#3B82F6'
            },
            {
                'name': 'Backend Development Team',
                'description': 'Handles server-side development, API design, and database management.',
                'owner': users[1],  # Bob
                'is_public': True,
                'color': '#10B981'
            },
            {
                'name': 'Design & UX Team',
                'description': 'Focuses on user experience design, prototyping, and design systems.',
                'owner': users[2],  # Carol
                'is_public': False,
                'max_members': 8,
                'color': '#F59E0B'
            },
            {
                'name': 'DevOps & Infrastructure',
                'description': 'Manages deployment pipelines, cloud infrastructure, and monitoring systems.',
                'owner': users[4],  # Eva
                'is_public': True,
                'color': '#8B5CF6'
            }
        ]

        teams = []
        for team_data in teams_data:
            owner = team_data.pop('owner')
            team = Team.objects.create(
                owner=owner,
                **team_data
            )
            teams.append(team)

            # Add owner as team member
            TeamMembership.objects.create(
                user=owner,
                team=team,
                role='OWNER',
                can_invite_members=True,
                can_manage_projects=True,
                can_edit_team=True
            )

            # Add other team members
            other_users = [u for u in users if u != owner]
            team_members = random.sample(other_users, random.randint(2, 4))
            
            for member in team_members:
                role = random.choice(['ADMIN', 'MEMBER', 'MEMBER'])  # More members than admins
                TeamMembership.objects.create(
                    user=member,
                    team=team,
                    role=role,
                    can_invite_members=(role == 'ADMIN'),
                    can_manage_projects=(role == 'ADMIN'),
                    can_edit_team=(role == 'ADMIN')
                )

        return teams

    def create_projects(self, users):
        projects_data = [
            {
                'name': 'Clarity Dashboard Redesign',
                'description': 'Complete overhaul of the main dashboard interface with improved UX and modern design patterns.',
                'priority': 'high',
                'status': 'active'
            },
            {
                'name': 'Mobile App Development',
                'description': 'Native mobile application for iOS and Android platforms with offline synchronization.',
                'priority': 'urgent',
                'status': 'active'
            },
            {
                'name': 'API Documentation Portal',
                'description': 'Interactive documentation portal for our REST API with code examples and testing tools.',
                'priority': 'medium',
                'status': 'active'
            },
            {
                'name': 'Performance Optimization',
                'description': 'Database query optimization and frontend performance improvements for faster load times.',
                'priority': 'high',
                'status': 'planning'
            },
            {
                'name': 'Security Audit Implementation',
                'description': 'Implementation of security recommendations from the recent audit report.',
                'priority': 'urgent',
                'status': 'active'
            }
        ]

        projects = []
        for i, project_data in enumerate(projects_data):
            project = Project.objects.create(
                name=project_data['name'],
                description=project_data['description'],
                priority=project_data['priority'],
                status=project_data['status'],
                owner=users[i % len(users)],
                start_date=timezone.now().date() - timedelta(days=random.randint(1, 30)),
                due_date=timezone.now().date() + timedelta(days=random.randint(30, 90))
            )
            projects.append(project)

            # Add team members to projects
            members = random.sample(users, random.randint(2, 4))
            for member in members:
                role = random.choice(['admin', 'editor', 'viewer'])
                ProjectMembership.objects.get_or_create(
                    project=project,
                    user=member,
                    defaults={'role': role}
                )

        return projects

    def assign_teams_to_projects(self, teams, projects):
        # Assign teams to projects based on project type
        project_team_assignments = [
            (projects[0], teams[0]),  # Dashboard Redesign → Frontend Team
            (projects[0], teams[2]),  # Dashboard Redesign → Design Team
            (projects[1], teams[0]),  # Mobile App → Frontend Team
            (projects[1], teams[1]),  # Mobile App → Backend Team
            (projects[2], teams[1]),  # API Documentation → Backend Team
            (projects[3], teams[1]),  # Performance Optimization → Backend Team
            (projects[3], teams[3]),  # Performance Optimization → DevOps Team
            (projects[4], teams[3]),  # Security Audit → DevOps Team
        ]

        for project, team in project_team_assignments:
            if not TeamProject.objects.filter(team=team, project=project).exists():
                TeamProject.objects.create(
                    team=team,
                    project=project,
                    assigned_by=team.owner
                )

        return project_team_assignments

    def create_boards_and_tasks(self, projects, users, teams):
        column_names = ['To Do', 'In Progress', 'Review', 'Done']
        
        # Create task tags first
        tag_data = [
            {'name': 'frontend', 'color': '#3B82F6'},
            {'name': 'backend', 'color': '#10B981'},
            {'name': 'design', 'color': '#F59E0B'},
            {'name': 'testing', 'color': '#EF4444'},
            {'name': 'documentation', 'color': '#6B7280'},
            {'name': 'api', 'color': '#8B5CF6'},
            {'name': 'mobile', 'color': '#EC4899'},
            {'name': 'security', 'color': '#F97316'},
        ]
        
        task_tags = []
        for tag_info in tag_data:
            tag, created = TaskTag.objects.get_or_create(
                name=tag_info['name'],
                defaults={'color': tag_info['color']}
            )
            task_tags.append(tag)
        
        task_templates = [
            {
                'title': 'User Research and Analysis',
                'description': 'Conduct user interviews and analyze current pain points in the dashboard interface.',
                'priority': 'high'
            },
            {
                'title': 'Wireframe Creation',
                'description': 'Create low-fidelity wireframes for the new dashboard layout.',
                'priority': 'medium'
            },
            {
                'title': 'Database Schema Design',
                'description': 'Design and implement new database schema for improved performance.',
                'priority': 'high'
            },
            {
                'title': 'Frontend Component Library',
                'description': 'Build reusable UI components using modern JavaScript frameworks.',
                'priority': 'medium'
            },
            {
                'title': 'API Endpoint Testing',
                'description': 'Comprehensive testing of all REST API endpoints with automated tests.',
                'priority': 'high'
            },
            {
                'title': 'Mobile UI Prototyping',
                'description': 'Create interactive prototypes for mobile app user interface.',
                'priority': 'medium'
            },
            {
                'title': 'Performance Monitoring Setup',
                'description': 'Implement monitoring tools for tracking application performance metrics.',
                'priority': 'low'
            },
            {
                'title': 'Security Vulnerability Assessment',
                'description': 'Assess and document potential security vulnerabilities in the current system.',
                'priority': 'urgent'
            },
            {
                'title': 'Documentation Writing',
                'description': 'Write comprehensive documentation for new features and API changes.',
                'priority': 'low'
            },
            {
                'title': 'Code Review Process',
                'description': 'Establish and document code review guidelines for the development team.',
                'priority': 'medium'
            }
        ]

        for project in projects:
            # Create board for each project
            board = Board.objects.create(
                name=f'{project.name} Board',
                description=f'Main kanban board for {project.name}',
                project=project,
                created_by=project.owner
            )

            # Create columns
            columns = []
            for i, column_name in enumerate(column_names):
                column = Column.objects.create(
                    name=column_name,
                    board=board,
                    order=i,
                    created_by=project.owner
                )
                columns.append(column)

            # Create tasks
            num_tasks = random.randint(8, 15)
            selected_tasks = random.sample(task_templates, min(num_tasks, len(task_templates)))
            
            for i, task_template in enumerate(selected_tasks):
                # Distribute tasks across columns with more in earlier stages
                if i < len(selected_tasks) * 0.4:
                    column = columns[0]  # To Do
                elif i < len(selected_tasks) * 0.7:
                    column = columns[1]  # In Progress
                elif i < len(selected_tasks) * 0.9:
                    column = columns[2]  # Review
                else:
                    column = columns[3]  # Done

                # Random due date
                due_date = None
                if random.choice([True, False]):
                    due_date = timezone.now() + timedelta(days=random.randint(1, 30))

                # Random assignee from project members
                project_members = [pm.user for pm in project.projectmembership_set.all()]
                assignee = random.choice(project_members) if project_members else None

                task = Task.objects.create(
                    title=task_template['title'],
                    description=task_template['description'],
                    column=column,
                    priority=task_template['priority'],
                    assignee=assignee,
                    due_date=due_date,
                    created_by=random.choice(users),
                    order=i
                )

                # Add some random tags
                selected_tags = random.sample(task_tags, random.randint(1, 3))
                task.tags.set(selected_tags)

        self.stdout.write(f'Created {len(projects)} projects with boards and tasks')
        self.stdout.write(f'Created {len(teams)} teams with memberships and project assignments')
