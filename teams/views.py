from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.urls import reverse
from django.db.models import Q, Count
from django.utils import timezone
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from .models import Team, TeamMembership, TeamInvitation, TeamProject
from .forms import TeamForm, TeamInvitationForm
from projects.models import Project


@login_required
def team_list(request):
    """
    List all teams the user has access to
    """
    # Teams user is a member of
    user_teams = Team.objects.filter(
        Q(members=request.user) | Q(owner=request.user)
    ).distinct().annotate(
        member_count=Count('members')
    ).order_by('name')
    
    # Public teams user can join
    public_teams = Team.objects.filter(
        is_public=True
    ).exclude(
        Q(members=request.user) | Q(owner=request.user)
    ).annotate(
        member_count=Count('members')
    ).order_by('name')
    
    context = {
        'user_teams': user_teams,
        'public_teams': public_teams,
    }
    
    return render(request, 'teams/list.html', context)


@login_required
def team_detail(request, team_id):
    """
    Team detail view showing members and projects
    """
    team = get_object_or_404(Team, id=team_id)
    
    # Check if user has access to this team
    if not (team.owner == request.user or team.members.filter(id=request.user.id).exists()):
        if not team.is_public:
            messages.error(request, 'You do not have access to this team.')
            return redirect('teams:list')
    
    members = TeamMembership.objects.filter(team=team).select_related('user').order_by('role', 'joined_at')
    team_projects = TeamProject.objects.filter(team=team).select_related('project').order_by('-assigned_at')
    
    # Get user's membership if they are a member
    user_membership = None
    if team.members.filter(id=request.user.id).exists():
        user_membership = TeamMembership.objects.get(team=team, user=request.user)
    
    context = {
        'team': team,
        'members': members,
        'team_projects': team_projects,
        'user_membership': user_membership,
        'is_owner': team.owner == request.user,
    }
    
    return render(request, 'teams/detail.html', context)


@login_required
def team_create(request):
    """
    Create a new team
    """
    if request.method == 'POST':
        form = TeamForm(request.POST, request.FILES)
        if form.is_valid():
            team = form.save(commit=False)
            team.owner = request.user
            team.save()
            
            # Add owner as team member
            TeamMembership.objects.create(
                user=request.user,
                team=team,
                role='OWNER',
                can_invite_members=True,
                can_manage_projects=True,
                can_edit_team=True
            )
            
            messages.success(request, f'Team "{team.name}" created successfully!')
            return redirect('teams:detail', team_id=team.id)
    else:
        form = TeamForm()
    
    context = {
        'form': form,
        'title': 'Create New Team',
    }
    
    return render(request, 'teams/form.html', context)


@login_required
def team_edit(request, team_id):
    """
    Edit an existing team
    """
    team = get_object_or_404(Team, id=team_id)
    
    # Check if user has permission to edit
    if team.owner != request.user:
        membership = TeamMembership.objects.filter(
            user=request.user, team=team, can_edit_team=True
        ).first()
        if not membership:
            messages.error(request, 'You do not have permission to edit this team.')
            return redirect('teams:detail', team_id=team.id)
    
    if request.method == 'POST':
        form = TeamForm(request.POST, request.FILES, instance=team)
        if form.is_valid():
            form.save()
            messages.success(request, f'Team "{team.name}" updated successfully!')
            return redirect('teams:detail', team_id=team.id)
    else:
        form = TeamForm(instance=team)
    
    context = {
        'form': form,
        'team': team,
        'title': f'Edit {team.name}',
    }
    
    return render(request, 'teams/form.html', context)


@login_required
def team_members(request, team_id):
    """
    Manage team members and invitations
    """
    team = get_object_or_404(Team, id=team_id)
    
    # Check if user has permission to manage members
    if team.owner != request.user:
        membership = TeamMembership.objects.filter(
            user=request.user, team=team, can_invite_members=True
        ).first()
        if not membership:
            messages.error(request, 'You do not have permission to manage members.')
            return redirect('teams:detail', team_id=team.id)
    
    members = TeamMembership.objects.filter(team=team).select_related('user')
    pending_invitations = TeamInvitation.objects.filter(
        team=team, status='PENDING'
    ).order_by('-created_at')
    
    if request.method == 'POST':
        form = TeamInvitationForm(request.POST, team=team)
        if form.is_valid():
            invitation = form.save(commit=False)
            invitation.team = team
            invitation.invited_by = request.user
            invitation.expires_at = timezone.now() + timezone.timedelta(days=7)
            invitation.save()
            
            # TODO: Send invitation email
            
            messages.success(request, f'Invitation sent to {invitation.email}')
            return redirect('teams:members', team_id=team.id)
    else:
        form = TeamInvitationForm(team=team)
    
    context = {
        'team': team,
        'members': members,
        'pending_invitations': pending_invitations,
        'form': form,
    }
    
    return render(request, 'teams/members.html', context)


@login_required
def team_join(request, team_id):
    """
    Join a public team
    """
    team = get_object_or_404(Team, id=team_id)
    
    if not team.is_public:
        messages.error(request, 'This team is not open for public joining.')
        return redirect('teams:list')
    
    if team.members.filter(id=request.user.id).exists():
        messages.info(request, 'You are already a member of this team.')
        return redirect('teams:detail', team_id=team.id)
    
    if not team.can_add_members():
        messages.error(request, 'This team has reached its maximum member limit.')
        return redirect('teams:list')
    
    # Add user as team member
    TeamMembership.objects.create(
        user=request.user,
        team=team,
        role='MEMBER'
    )
    
    messages.success(request, f'You have joined the team "{team.name}"!')
    return redirect('teams:detail', team_id=team.id)


@login_required
def team_leave(request, team_id):
    """
    Leave a team
    """
    team = get_object_or_404(Team, id=team_id)
    
    if team.owner == request.user:
        messages.error(request, 'Team owners cannot leave their team. Transfer ownership or delete the team instead.')
        return redirect('teams:detail', team_id=team.id)
    
    membership = TeamMembership.objects.filter(team=team, user=request.user).first()
    if not membership:
        messages.error(request, 'You are not a member of this team.')
        return redirect('teams:list')
    
    membership.delete()
    messages.success(request, f'You have left the team "{team.name}".')
    return redirect('teams:list')


@login_required
def team_projects(request, team_id):
    """
    Manage team project assignments
    """
    team = get_object_or_404(Team, id=team_id)
    
    # Check if user has permission to manage projects
    if team.owner != request.user:
        membership = TeamMembership.objects.filter(
            user=request.user, team=team, can_manage_projects=True
        ).first()
        if not membership:
            messages.error(request, 'You do not have permission to manage team projects.')
            return redirect('teams:detail', team_id=team.id)
    
    # Get projects assigned to this team
    team_projects = TeamProject.objects.filter(team=team).select_related('project')
    
    # Get available projects that the user owns or can manage
    available_projects = Project.objects.filter(
        Q(owner=request.user) | Q(projectmembership__user=request.user, projectmembership__can_manage_members=True)
    ).exclude(
        id__in=team_projects.values_list('project_id', flat=True)
    ).distinct()
    
    context = {
        'team': team,
        'team_projects': team_projects,
        'available_projects': available_projects,
    }
    
    return render(request, 'teams/projects.html', context)


@login_required
def assign_project_to_team(request, team_id, project_id):
    """
    Assign a project to a team
    """
    team = get_object_or_404(Team, id=team_id)
    project = get_object_or_404(Project, id=project_id)
    
    # Check permissions
    if team.owner != request.user:
        membership = TeamMembership.objects.filter(
            user=request.user, team=team, can_manage_projects=True
        ).first()
        if not membership:
            messages.error(request, 'You do not have permission to manage team projects.')
            return redirect('teams:detail', team_id=team.id)
    
    # Check if user can manage this project
    if project.owner != request.user:
        project_membership = project.projectmembership_set.filter(
            user=request.user, can_manage_members=True
        ).first()
        if not project_membership:
            messages.error(request, 'You do not have permission to assign this project.')
            return redirect('teams:projects', team_id=team.id)
    
    # Check if already assigned
    if TeamProject.objects.filter(team=team, project=project).exists():
        messages.warning(request, 'This project is already assigned to the team.')
        return redirect('teams:projects', team_id=team.id)
    
    # Create assignment
    TeamProject.objects.create(
        team=team,
        project=project,
        assigned_by=request.user
    )
    
    # Add all team members to the project if they're not already members
    for team_member in team.members.all():
        if not project.members.filter(id=team_member.id).exists():
            from projects.models import ProjectMembership
            ProjectMembership.objects.create(
                user=team_member,
                project=project,
                role='MEMBER'
            )
    
    messages.success(request, f'Project "{project.name}" assigned to team "{team.name}"!')
    return redirect('teams:projects', team_id=team.id)


@login_required
@require_POST
def unassign_project(request, team_id):
    """
    Unassign project from team via AJAX
    """
    try:
        import json
        data = json.loads(request.body)
        team_project_id = data.get('team_project_id')
        
        team = get_object_or_404(Team, id=team_id)
        team_project = get_object_or_404(TeamProject, id=team_project_id, team=team)
        
        # Check if user has permission to manage projects
        if team.owner != request.user:
            membership = TeamMembership.objects.filter(
                user=request.user, team=team, can_manage_projects=True
            ).first()
            if not membership:
                return JsonResponse({'success': False, 'error': 'Permission denied'})
        
        project_name = team_project.project.name
        team_project.delete()
        
        return JsonResponse({
            'success': True,
            'message': f'Project "{project_name}" has been unassigned from the team'
        })
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


@login_required
@require_POST
def edit_member(request, team_id):
    """
    Edit team member role and permissions via AJAX
    """
    try:
        import json
        data = json.loads(request.body)
        membership_id = data.get('membership_id')
        
        team = get_object_or_404(Team, id=team_id)
        membership = get_object_or_404(TeamMembership, id=membership_id, team=team)
        
        # Check if user has permission to edit members
        if team.owner != request.user:
            return JsonResponse({'success': False, 'error': 'Only team owners can edit members'})
        
        # Prevent owner from changing their own role
        if membership.user == team.owner:
            return JsonResponse({'success': False, 'error': 'Cannot modify owner role'})
        
        # Update role and permissions
        membership.role = data.get('role', membership.role)
        membership.can_invite_members = data.get('can_invite_members', False)
        membership.can_manage_projects = data.get('can_manage_projects', False)
        membership.can_edit_team = data.get('can_edit_team', False)
        membership.save()
        
        return JsonResponse({
            'success': True,
            'message': f'Updated {membership.user.get_full_name()} successfully'
        })
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


@login_required
@require_POST
def remove_member(request, team_id):
    """
    Remove team member via AJAX
    """
    try:
        import json
        data = json.loads(request.body)
        membership_id = data.get('membership_id')
        
        team = get_object_or_404(Team, id=team_id)
        membership = get_object_or_404(TeamMembership, id=membership_id, team=team)
        
        # Check if user has permission to remove members
        if team.owner != request.user:
            return JsonResponse({'success': False, 'error': 'Only team owners can remove members'})
        
        # Prevent owner from removing themselves
        if membership.user == team.owner:
            return JsonResponse({'success': False, 'error': 'Team owners cannot remove themselves'})
        
        member_name = membership.user.get_full_name()
        membership.delete()
        
        return JsonResponse({
            'success': True,
            'message': f'{member_name} has been removed from the team'
        })
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


@login_required
@require_POST
def cancel_invitation(request, team_id):
    """
    Cancel team invitation via AJAX
    """
    try:
        import json
        data = json.loads(request.body)
        invitation_id = data.get('invitation_id')
        
        team = get_object_or_404(Team, id=team_id)
        invitation = get_object_or_404(TeamInvitation, id=invitation_id, team=team)
        
        # Check if user has permission to cancel invitations
        if team.owner != request.user and invitation.invited_by != request.user:
            return JsonResponse({'success': False, 'error': 'Permission denied'})
        
        invitation_email = invitation.email
        invitation.delete()
        
        return JsonResponse({
            'success': True,
            'message': f'Invitation to {invitation_email} has been canceled'
        })
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})
