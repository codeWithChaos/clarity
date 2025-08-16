from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.utils import timezone
from django.db import models
from django.contrib.auth import get_user_model
import json
from .models import Board, Column, Task, TaskComment, TaskAttachment, TaskActivity
from .forms import TaskForm, ColumnForm, TaskCommentForm


@login_required
def board_view(request, board_id):
    """
    Main Kanban board view
    """
    board = get_object_or_404(Board, id=board_id)
    
    # Check if user has access to this board's project
    project = board.project
    if not (project.owner == request.user or project.members.filter(id=request.user.id).exists()):
        messages.error(request, 'You do not have access to this board.')
        return redirect('projects:dashboard')
    
    # Get columns with tasks ordered by position
    columns = board.columns.prefetch_related(
        'tasks__assignee', 'tasks__tags'
    ).order_by('order')
    
    # Get project members for task assignment (include owner + members)
    project_members_ids = set([project.owner.id])
    project_members_ids.update(project.members.values_list('id', flat=True))
    
    # Get all users who can be assigned tasks (owner + members)
    from django.contrib.auth import get_user_model
    User = get_user_model()
    project_members = User.objects.filter(id__in=project_members_ids).order_by('first_name', 'last_name')
    
    context = {
        'board': board,
        'project': project,
        'columns': columns,
        'project_members': project_members,
    }
    
    return render(request, 'kanban/board.html', context)


@login_required
def task_detail(request, task_id):
    """
    Task detail view with comments and attachments
    """
    task = get_object_or_404(Task.objects.select_related('column__board__project', 'assignee', 'created_by'), id=task_id)
    
    # Check if user has access to this task's project
    project = task.column.board.project
    if not (project.owner == request.user or project.members.filter(id=request.user.id).exists()):
        messages.error(request, 'You do not have access to this task.')
        return redirect('projects:dashboard')
    
    comments = task.comments.select_related('author').order_by('created_at')
    attachments = task.attachments.select_related('uploaded_by').order_by('-uploaded_at')
    activities = task.activities.select_related('user').order_by('-created_at')[:20]
    
    # Get project members for task assignment (include owner + members)
    project_members_ids = set([project.owner.id])
    project_members_ids.update(project.members.values_list('id', flat=True))
    
    # Get all users who can be assigned tasks (owner + members)
    from django.contrib.auth import get_user_model
    User = get_user_model()
    project_members = User.objects.filter(id__in=project_members_ids).order_by('first_name', 'last_name')
    
    if request.method == 'POST':
        comment_form = TaskCommentForm(request.POST)
        if comment_form.is_valid():
            comment = comment_form.save(commit=False)
            comment.task = task
            comment.author = request.user
            comment.save()
            
            # Create activity log
            TaskActivity.objects.create(
                task=task,
                user=request.user,
                action='COMMENTED',
                description=f'Added a comment'
            )
            
            messages.success(request, 'Comment added successfully.')
            return redirect('kanban:task_detail', task_id=task.id)
    else:
        comment_form = TaskCommentForm()
    
    context = {
        'task': task,
        'project': project,
        'project_members': project_members,
        'comments': comments,
        'attachments': attachments,
        'activities': activities,
        'comment_form': comment_form,
    }
    
    return render(request, 'kanban/task_detail.html', context)


@login_required
@require_POST
@csrf_exempt
def move_task_ajax(request):
    """
    AJAX endpoint for moving tasks between columns
    """
    try:
        data = json.loads(request.body)
        task_id = data.get('task_id')
        column_id = data.get('column_id')
        new_order = data.get('order', 0)
        
        task = get_object_or_404(Task.objects.select_related('column__board__project'), id=task_id)
        new_column = get_object_or_404(Column, id=column_id)
        
        # Check if user has access
        project = task.column.board.project
        if not (project.owner == request.user or project.members.filter(id=request.user.id).exists()):
            return JsonResponse({'success': False, 'error': 'Access denied'})
        
        old_column = task.column
        task.column = new_column
        task.order = new_order
        
        # Mark as completed if moved to done column
        if new_column.is_done_column and task.status != 'COMPLETED':
            task.status = 'COMPLETED'
            task.completed_at = timezone.now()
        elif not new_column.is_done_column and task.status == 'COMPLETED':
            task.status = 'IN_PROGRESS'
            task.completed_at = None
        
        task.save()
        
        # Create activity log
        TaskActivity.objects.create(
            task=task,
            user=request.user,
            action='MOVED',
            description=f'Moved from "{old_column.name}" to "{new_column.name}"',
            old_value=old_column.name,
            new_value=new_column.name
        )
        
        return JsonResponse({'success': True})
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


@login_required
@require_POST
@csrf_exempt
def create_task_ajax(request):
    """
    AJAX endpoint for creating new tasks
    """
    try:
        data = json.loads(request.body)
        column_id = data.get('column_id')
        title = data.get('title', '').strip()
        description = data.get('description', '').strip()
        priority = data.get('priority', 'MEDIUM')
        assignee_id = data.get('assignee_id')
        due_date = data.get('due_date')
        
        if not title:
            return JsonResponse({'success': False, 'error': 'Title is required'})
        
        column = get_object_or_404(Column, id=column_id)
        
        # Check if user has access
        project = column.board.project
        if not (project.owner == request.user or project.members.filter(id=request.user.id).exists()):
            return JsonResponse({'success': False, 'error': 'Access denied: You must be a project member to create tasks'})
        
        # Get assignee if provided
        assignee = None
        if assignee_id:
            
            User = get_user_model()
            try:
                assignee = User.objects.get(id=assignee_id)
                # Verify assignee has access to the project
                if not (assignee == project.owner or project.members.filter(id=assignee.id).exists()):
                    return JsonResponse({'success': False, 'error': 'Assignee must be a project member'})
            except User.DoesNotExist:
                return JsonResponse({'success': False, 'error': 'Invalid assignee selected'})
        
        # Parse due date if provided
        parsed_due_date = None
        if due_date:
            try:
                from datetime import datetime
                parsed_due_date = datetime.fromisoformat(due_date.replace('Z', '+00:00'))
            except ValueError:
                return JsonResponse({'success': False, 'error': 'Invalid due date format'})
        
        # Get next order number
        max_order = column.tasks.aggregate(models.Max('order'))['order__max'] or 0
        
        task = Task.objects.create(
            title=title,
            description=description,
            priority=priority,
            assignee=assignee,
            due_date=parsed_due_date,
            column=column,
            created_by=request.user,
            order=max_order + 1
        )
        
        # Create activity log
        TaskActivity.objects.create(
            task=task,
            user=request.user,
            action='CREATED',
            description=f'Created task "{title}"'
        )
        
        return JsonResponse({
            'success': True,
            'task': {
                'id': str(task.id),
                'title': task.title,
                'description': task.description,
                'priority': task.priority,
                'assignee': task.assignee.get_full_name() if task.assignee else None,
                'due_date': task.due_date.isoformat() if task.due_date else None,
            }
        })
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


@login_required
@require_POST
@csrf_exempt
def update_task_ajax(request):
    """
    AJAX endpoint for updating task details
    """
    try:
        data = json.loads(request.body)
        task_id = data.get('task_id')
        
        task = get_object_or_404(Task.objects.select_related('column__board__project'), id=task_id)
        
        # Check if user has access
        project = task.column.board.project
        if not (project.owner == request.user or project.members.filter(id=request.user.id).exists()):
            return JsonResponse({'success': False, 'error': 'Access denied'})
        
        # Update fields if provided
        changes = []
        if 'title' in data:
            old_title = task.title
            task.title = data['title']
            changes.append(f'Title changed from "{old_title}" to "{task.title}"')
        
        if 'description' in data:
            task.description = data['description']
            changes.append('Description updated')
        
        if 'priority' in data:
            old_priority = task.get_priority_display()
            task.priority = data['priority']
            changes.append(f'Priority changed from {old_priority} to {task.get_priority_display()}')
        
        if 'assignee_id' in data:
            old_assignee = task.assignee.get_full_name() if task.assignee else 'Unassigned'
            if data['assignee_id']:
                task.assignee_id = data['assignee_id']
                new_assignee = task.assignee.get_full_name()
            else:
                task.assignee = None
                new_assignee = 'Unassigned'
            changes.append(f'Assignee changed from {old_assignee} to {new_assignee}')
        
        task.save()
        
        # Create activity log for changes
        if changes:
            TaskActivity.objects.create(
                task=task,
                user=request.user,
                action='UPDATED',
                description='; '.join(changes)
            )
        
        return JsonResponse({'success': True})
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


@login_required
@require_POST
@csrf_exempt
def delete_task_ajax(request):
    """
    AJAX endpoint for deleting tasks
    """
    try:
        data = json.loads(request.body)
        task_id = data.get('task_id')
        
        task = get_object_or_404(Task.objects.select_related('column__board__project'), id=task_id)
        
        # Check if user has permission to delete
        project = task.column.board.project
        membership = project.projectmembership_set.filter(user=request.user).first()
        
        if not (project.owner == request.user or (membership and membership.can_delete_tasks)):
            return JsonResponse({'success': False, 'error': 'Permission denied'})
        
        task_title = task.title
        task.delete()
        
        return JsonResponse({'success': True, 'message': f'Task "{task_title}" deleted successfully'})
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


@login_required
@require_POST
@csrf_exempt
def create_column_ajax(request):
    """
    AJAX endpoint for creating new columns
    """
    try:
        data = json.loads(request.body)
        board_id = data.get('board_id')
        name = data.get('name', '').strip()
        color = data.get('color', '#3B82F6')
        
        if not name:
            return JsonResponse({'success': False, 'error': 'Name is required'})
        
        board = get_object_or_404(Board, id=board_id)
        
        # Check if user has permission
        project = board.project
        
        # Project owner always has permission
        if project.owner == request.user:
            has_permission = True
        else:
            # Check membership permissions
            membership = project.projectmembership_set.filter(user=request.user).first()
            has_permission = membership and membership.can_create_columns
        
        if not has_permission:
            return JsonResponse({'success': False, 'error': 'Permission denied'})
        
        # Get next order number
        max_order = board.columns.aggregate(models.Max('order'))['order__max'] or 0
        
        column = Column.objects.create(
            board=board,
            name=name,
            color=color,
            order=max_order + 1,
            created_by=request.user
        )
        
        return JsonResponse({
            'success': True,
            'column': {
                'id': str(column.id),
                'name': column.name,
                'color': column.color,
            }
        })
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


@login_required
@require_POST
@csrf_exempt
def update_column_ajax(request):
    """
    AJAX endpoint for updating column details
    """
    try:
        data = json.loads(request.body)
        column_id = data.get('column_id')
        
        column = get_object_or_404(Column, id=column_id)
        
        # Check if user has permission
        project = column.board.project
        
        # Project owner always has permission
        if project.owner == request.user:
            has_permission = True
        else:
            # Check membership permissions
            membership = project.projectmembership_set.filter(user=request.user).first()
            has_permission = membership and membership.can_create_columns
        
        if not has_permission:
            return JsonResponse({'success': False, 'error': 'Permission denied'})
        
        # Update fields if provided
        if 'name' in data:
            column.name = data['name']
        
        if 'color' in data:
            column.color = data['color']
        
        if 'wip_limit' in data:
            column.wip_limit = data['wip_limit'] if data['wip_limit'] else None
        
        column.save()
        
        return JsonResponse({'success': True})
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


@login_required
@require_POST
@csrf_exempt
def delete_column_ajax(request):
    """
    AJAX endpoint for deleting columns
    """
    try:
        data = json.loads(request.body)
        column_id = data.get('column_id')
        
        column = get_object_or_404(Column, id=column_id)
        
        # Check if user has permission
        project = column.board.project
        
        if project.owner != request.user:
            return JsonResponse({'success': False, 'error': 'Only project owner can delete columns'})
        
        # Check if column has tasks
        if column.tasks.exists():
            return JsonResponse({'success': False, 'error': 'Cannot delete column with tasks'})
        
        column_name = column.name
        column.delete()
        
        return JsonResponse({'success': True, 'message': f'Column "{column_name}" deleted successfully'})
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})
