from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.db.models import Q, Count
from django.utils import timezone
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.conf import settings
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
import json
from .models import Project, ProjectMembership, ProjectInvitation
from .forms import ProjectForm, ProjectInvitationForm
from kanban.models import Board, Column, Task

User = get_user_model()


@login_required
def dashboard(request):
    """
    Main dashboard view showing user's projects and recent activity
    """
    user = request.user
    
    # Get user's projects with task counts
    projects = Project.objects.filter(
        Q(owner=user) | Q(members=user)
    ).distinct().annotate(
        task_count=Count('boards__columns__tasks')
    ).order_by('-updated_at')[:6]
    
    # Get recent tasks assigned to user
    recent_tasks = Task.objects.filter(
        assignee=user
    ).select_related('column', 'column__board', 'column__board__project').order_by('-updated_at')[:5]
    
    # Get overdue tasks
    overdue_tasks = Task.objects.filter(
        assignee=user,
        due_date__lt=timezone.now(),
        status__in=['OPEN', 'IN_PROGRESS']
    ).count()
    
    # Get pending invitations
    pending_invitations = ProjectInvitation.objects.filter(
        email=user.email,
        status='PENDING',
        expires_at__gt=timezone.now()
    ).count()
    
    context = {
        'projects': projects,
        'recent_tasks': recent_tasks,
        'overdue_tasks': overdue_tasks,
        'pending_invitations': pending_invitations,
        'total_projects': projects.count(),
    }
    
    return render(request, 'projects/dashboard.html', context)


@login_required
def project_list(request):
    """
    List all projects the user has access to with pagination
    """
    user = request.user
    query = request.GET.get('q', '')
    status_filter = request.GET.get('status', '')
    page = request.GET.get('page', 1)
    per_page = request.GET.get('per_page', 9)
    
    # Convert per_page to int and validate
    try:
        per_page = int(per_page)
        if per_page not in [9, 18, 30] and per_page != 0:
            per_page = 9
    except ValueError:
        per_page = 9
    
    projects = Project.objects.filter(
        Q(owner=user) | Q(members=user)
    ).distinct().annotate(
        task_count=Count('boards__columns__tasks')
    )
    
    if query:
        projects = projects.filter(
            Q(name__icontains=query) | Q(description__icontains=query)
        )
    
    if status_filter:
        projects = projects.filter(status=status_filter)
    
    projects = projects.order_by('-updated_at')
    
    # Handle pagination
    if per_page == 0:
        # Show all projects
        page_obj = None
        projects_page = projects
        is_paginated = False
    else:
        # Paginate projects
        paginator = Paginator(projects, per_page)
        
        try:
            projects_page = paginator.page(page)
        except PageNotAnInteger:
            # If page is not an integer, deliver first page
            projects_page = paginator.page(1)
        except EmptyPage:
            # If page is out of range, deliver last page of results
            projects_page = paginator.page(paginator.num_pages)
        
        page_obj = projects_page
        is_paginated = paginator.num_pages > 1
    
    context = {
        'projects': projects_page,
        'page_obj': page_obj,
        'is_paginated': is_paginated,
        'query': query,
        'status_filter': status_filter,
        'status_choices': Project.STATUS_CHOICES,
        'per_page': per_page,
        'total_projects': projects.count(),
    }
    
    return render(request, 'projects/list.html', context)


@login_required
def project_detail(request, project_id):
    """
    Project detail view showing boards and basic information
    """
    project = get_object_or_404(Project, id=project_id)
    
    # Check if user has access to this project
    if not (project.owner == request.user or project.members.filter(id=request.user.id).exists()):
        messages.error(request, 'You do not have access to this project.')
        return redirect('projects:list')
    
    # Get or create default board
    default_board = project.boards.filter(is_default=True).first()
    if not default_board:
        default_board = Board.objects.create(
            project=project,
            name='Main Board',
            is_default=True,
            created_by=request.user
        )
        
        # Create default columns
        default_columns = [
            ('To Do', 'TODO', '#3B82F6'),
            ('In Progress', 'IN_PROGRESS', '#FBBF24'),
            ('Review', 'REVIEW', '#8B5CF6'),
            ('Done', 'DONE', '#10B981'),
        ]
        
        for i, (name, col_type, color) in enumerate(default_columns):
            Column.objects.create(
                board=default_board,
                name=name,
                column_type=col_type,
                color=color,
                order=i,
                is_done_column=(col_type == 'DONE'),
                created_by=request.user
            )
    
    # Redirect to the board view
    return redirect('kanban:board', board_id=default_board.id)


@login_required
def project_create(request):
    """
    Create a new project
    """
    if request.method == 'POST':
        form = ProjectForm(request.POST)
        if form.is_valid():
            project = form.save(commit=False)
            project.owner = request.user
            project.save()
            
            # Create project membership for owner
            ProjectMembership.objects.create(
                user=request.user,
                project=project,
                role='OWNER',
                can_edit_project=True,
                can_manage_members=True,
                can_delete_tasks=True,
                can_create_columns=True
            )
            
            messages.success(request, f'Project "{project.name}" created successfully!')
            return redirect('projects:detail', project_id=project.id)
    else:
        form = ProjectForm()
    
    return render(request, 'projects/create.html', {'form': form})


@login_required
def project_edit(request, project_id):
    """
    Edit an existing project
    """
    project = get_object_or_404(Project, id=project_id)
    
    # Check if user has permission to edit
    if project.owner != request.user:
        membership = ProjectMembership.objects.filter(
            user=request.user, project=project, can_edit_project=True
        ).first()
        if not membership:
            messages.error(request, 'You do not have permission to edit this project.')
            return redirect('projects:detail', project_id=project.id)
    
    if request.method == 'POST':
        form = ProjectForm(request.POST, instance=project)
        if form.is_valid():
            form.save()
            messages.success(request, f'Project "{project.name}" updated successfully!')
            return redirect('projects:detail', project_id=project.id)
    else:
        form = ProjectForm(instance=project)
    
    return render(request, 'projects/edit.html', {'form': form, 'project': project})


@login_required
def project_members(request, project_id):
    """
    Manage project members and invitations
    """
    project = get_object_or_404(Project, id=project_id)
    
    # Check if user has permission to manage members
    if project.owner != request.user:
        membership = ProjectMembership.objects.filter(
            user=request.user, project=project, can_manage_members=True
        ).first()
        if not membership:
            messages.error(request, 'You do not have permission to manage members.')
            return redirect('projects:detail', project_id=project.id)
    
    members = ProjectMembership.objects.filter(project=project).select_related('user')
    pending_invitations = ProjectInvitation.objects.filter(
        project=project, status='PENDING'
    ).order_by('-created_at')
    
    if request.method == 'POST':
        form = ProjectInvitationForm(request.POST)
        if form.is_valid():
            invitation = form.save(commit=False)
            invitation.project = project
            invitation.invited_by = request.user
            invitation.expires_at = timezone.now() + timezone.timedelta(days=7)
            invitation.save()
            
            # Send invitation email
            if send_invitation_email(invitation):
                messages.success(request, f'Invitation sent to {invitation.email}')
            else:
                messages.warning(request, f'Invitation created for {invitation.email}, but email could not be sent.')
            
            return redirect('projects:members', project_id=project.id)
    else:
        form = ProjectInvitationForm()
    
    context = {
        'project': project,
        'members': members,
        'pending_invitations': pending_invitations,
        'form': form,
    }
    
    return render(request, 'projects/members.html', context)


@login_required
@login_required
@require_POST
@csrf_exempt
def update_member_permissions_ajax(request):
    """
    AJAX endpoint for updating member permissions
    """
    try:
        data = json.loads(request.body)
        membership_id = data.get('membership_id')
        
        if not membership_id:
            return JsonResponse({'success': False, 'error': 'Missing membership_id'})
        
        membership = get_object_or_404(ProjectMembership, id=membership_id)
        project = membership.project
        
        # Check if user has permission to manage members
        if project.owner != request.user:
            user_membership = ProjectMembership.objects.filter(
                user=request.user, project=project, can_manage_members=True
            ).first()
            if not user_membership:
                return JsonResponse({'success': False, 'error': 'Permission denied'})
        
        # Update permissions
        membership.role = data.get('role', membership.role)
        membership.can_edit_project = data.get('can_edit_project', False)
        membership.can_manage_members = data.get('can_manage_members', False)
        membership.can_delete_tasks = data.get('can_delete_tasks', False)
        membership.can_create_columns = data.get('can_create_columns', False)
        membership.save()
        
        return JsonResponse({
            'success': True,
            'message': f'Updated permissions for {membership.user.get_full_name()}'
        })
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


@login_required
@require_POST
@csrf_exempt
def remove_member_ajax(request):
    """
    AJAX endpoint for removing project members
    """
    try:
        data = json.loads(request.body)
        membership_id = data.get('membership_id')
        
        membership = get_object_or_404(ProjectMembership, id=membership_id)
        project = membership.project
        
        # Check if user has permission to manage members
        if project.owner != request.user:
            user_membership = ProjectMembership.objects.filter(
                user=request.user, project=project, can_manage_members=True
            ).first()
            if not user_membership:
                return JsonResponse({'success': False, 'error': 'Permission denied'})
        
        # Don't allow removing the project owner
        if membership.user == project.owner:
            return JsonResponse({'success': False, 'error': 'Cannot remove project owner'})
        
        member_name = membership.user.get_full_name()
        membership.delete()
        
        return JsonResponse({
            'success': True,
            'message': f'Removed {member_name} from the project'
        })
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


@login_required
@require_POST
@csrf_exempt
def cancel_invitation_ajax(request):
    """
    AJAX endpoint for canceling project invitations
    """
    try:
        data = json.loads(request.body)
        invitation_id = data.get('invitation_id')
        
        invitation = get_object_or_404(ProjectInvitation, id=invitation_id)
        project = invitation.project
        
        # Check if user has permission to manage members
        if project.owner != request.user:
            user_membership = ProjectMembership.objects.filter(
                user=request.user, project=project, can_manage_members=True
            ).first()
            if not user_membership:
                return JsonResponse({'success': False, 'error': 'Permission denied'})
        
        invitation_email = invitation.email
        invitation.delete()
        
        return JsonResponse({
            'success': True,
            'message': f'Cancelled invitation for {invitation_email}'
        })
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


@login_required
@require_POST
@csrf_exempt
def resend_invitation_ajax(request):
    """
    AJAX endpoint for resending project invitations
    """
    try:
        data = json.loads(request.body)
        invitation_id = data.get('invitation_id')
        
        invitation = get_object_or_404(ProjectInvitation, id=invitation_id)
        project = invitation.project
        
        # Check if user has permission to manage members
        if project.owner != request.user:
            user_membership = ProjectMembership.objects.filter(
                user=request.user, project=project, can_manage_members=True
            ).first()
            if not user_membership:
                return JsonResponse({'success': False, 'error': 'Permission denied'})
        
        # Update invitation timestamp
        invitation.created_at = timezone.now()
        invitation.expires_at = timezone.now() + timezone.timedelta(days=7)
        invitation.save()
        
        # Send invitation email
        success_message = f'Resent invitation to {invitation.email}'
        if not send_invitation_email(invitation):
            success_message = f'Invitation updated for {invitation.email}, but email could not be sent.'
        
        return JsonResponse({
            'success': True,
            'message': success_message
        })
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


@login_required
@require_POST
@csrf_exempt
def get_member_permissions_ajax(request):
    """
    AJAX endpoint for getting current member permissions
    """
    try:
        data = json.loads(request.body)
        membership_id = data.get('membership_id')
        
        membership = get_object_or_404(ProjectMembership, id=membership_id)
        project = membership.project
        
        # Check if user has permission to view member details
        if project.owner != request.user:
            user_membership = ProjectMembership.objects.filter(
                user=request.user, project=project
            ).first()
            if not user_membership:
                return JsonResponse({'success': False, 'error': 'Permission denied'})
        
        return JsonResponse({
            'success': True,
            'member': {
                'id': membership.id,
                'name': membership.user.get_full_name(),
                'email': membership.user.email,
                'role': membership.role,
                'can_edit_project': membership.can_edit_project,
                'can_manage_members': membership.can_manage_members,
                'can_delete_tasks': membership.can_delete_tasks,
            }
        })
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


def send_invitation_email(invitation):
    """
    Send invitation email to the invited user
    """
    try:
        # Get absolute URL for acceptance links
        accept_url = settings.SITE_URL + invitation.get_accept_url() + f'?token={invitation.token}'
        decline_url = settings.SITE_URL + invitation.get_decline_url() + f'?token={invitation.token}'
        
        context = {
            'invitation': invitation,
            'project': invitation.project,
            'invited_by': invitation.invited_by,
            'role': invitation.role,
            'message': invitation.message,
            'expires_at': invitation.expires_at,
            'accept_url': accept_url,
            'decline_url': decline_url,
        }
        
        # Render email templates
        html_content = render_to_string('emails/project_invitation.html', context)
        text_content = render_to_string('emails/project_invitation.txt', context)
        
        # Send email
        send_mail(
            subject=f'You\'re invited to join {invitation.project.name} on Clarity',
            message=text_content,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[invitation.email],
            html_message=html_content,
            fail_silently=False,
        )
        return True
    except Exception as e:
        print(f"Error sending invitation email: {str(e)}")
        return False


def accept_invitation(request, invitation_id):
    """
    Handle invitation acceptance
    """
    token = request.GET.get('token')
    if not token:
        messages.error(request, 'Invalid invitation link.')
        return redirect('projects:list')
    
    try:
        invitation = get_object_or_404(ProjectInvitation, id=invitation_id, token=token)
        
        # Check if invitation is still valid
        if not invitation.can_be_accepted():
            if invitation.is_expired():
                messages.error(request, 'This invitation has expired.')
            else:
                messages.error(request, 'This invitation is no longer valid.')
            return redirect('projects:list')
        
        # If user is not logged in, redirect to login with invitation info
        if not request.user.is_authenticated:
            # Store invitation ID in session for after login
            request.session['pending_invitation'] = str(invitation_id)
            request.session['invitation_token'] = token
            messages.info(request, 'Please log in or create an account to accept this invitation.')
            return redirect('login')
        
        # Check if user's email matches invitation email
        if request.user.email != invitation.email:
            messages.error(request, 'This invitation was sent to a different email address.')
            return redirect('projects:list')
        
        # Check if user is already a member
        if ProjectMembership.objects.filter(user=request.user, project=invitation.project).exists():
            messages.warning(request, 'You are already a member of this project.')
            return redirect('projects:detail', project_id=invitation.project.id)
        
        # Create membership
        membership = ProjectMembership.objects.create(
            user=request.user,
            project=invitation.project,
            role=invitation.role,
            can_edit_project=True if invitation.role in ['ADMIN', 'MANAGER'] else False,
            can_manage_members=True if invitation.role == 'ADMIN' else False,
            can_delete_tasks=True if invitation.role in ['ADMIN', 'MANAGER'] else False,
            can_create_columns=True if invitation.role in ['ADMIN', 'MANAGER'] else False,
        )
        
        # Update invitation status
        invitation.status = 'ACCEPTED'
        invitation.responded_at = timezone.now()
        invitation.save()
        
        messages.success(request, f'Welcome to {invitation.project.name}! You have been added as a {invitation.role.lower()}.')
        return redirect('projects:detail', project_id=invitation.project.id)
        
    except Exception as e:
        messages.error(request, 'An error occurred while processing your invitation.')
        return redirect('projects:list')


def decline_invitation(request, invitation_id):
    """
    Handle invitation decline
    """
    token = request.GET.get('token')
    if not token:
        messages.error(request, 'Invalid invitation link.')
        return redirect('projects:list')
    
    try:
        invitation = get_object_or_404(ProjectInvitation, id=invitation_id, token=token)
        
        # Check if invitation is still valid
        if not invitation.can_be_accepted():
            if invitation.is_expired():
                messages.error(request, 'This invitation has already expired.')
            else:
                messages.error(request, 'This invitation is no longer valid.')
            return redirect('projects:list')
        
        # Update invitation status
        invitation.status = 'DECLINED'
        invitation.responded_at = timezone.now()
        invitation.save()
        
        messages.info(request, f'You have declined the invitation to join {invitation.project.name}.')
        
        # If user is logged in, redirect to projects list, otherwise to home
        if request.user.is_authenticated:
            return redirect('projects:list')
        else:
            return redirect('projects:list')  # Fallback to projects list
            
    except Exception as e:
        messages.error(request, 'An error occurred while processing your invitation.')
        return redirect('projects:list')
