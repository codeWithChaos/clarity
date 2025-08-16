from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.contrib import messages
from django.core.paginator import Paginator
from .models import Notification, DeadlineReminder
from .services import NotificationService


@login_required
def notification_list(request):
    """Display user's notifications"""
    notifications = Notification.objects.filter(user=request.user)
    
    # Filter by read status
    filter_status = request.GET.get('status', 'all')
    if filter_status == 'unread':
        notifications = notifications.filter(is_read=False)
    elif filter_status == 'read':
        notifications = notifications.filter(is_read=True)
    
    # Paginate notifications
    paginator = Paginator(notifications, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Get unread count
    unread_count = NotificationService.get_unread_count(request.user)
    
    context = {
        'page_obj': page_obj,
        'filter_status': filter_status,
        'unread_count': unread_count,
    }
    
    return render(request, 'notifications/list.html', context)


@login_required
def mark_notification_read(request, notification_id):
    """Mark a notification as read"""
    if request.method == 'POST':
        success = NotificationService.mark_notification_as_read(
            notification_id, request.user
        )
        
        if request.headers.get('Content-Type') == 'application/json':
            return JsonResponse({'success': success})
        
        if success:
            messages.success(request, 'Notification marked as read.')
        else:
            messages.error(request, 'Notification not found.')
    
    return redirect('notifications:list')


@login_required
def mark_all_read(request):
    """Mark all notifications as read"""
    if request.method == 'POST':
        notifications = Notification.objects.filter(
            user=request.user, 
            is_read=False
        )
        
        count = notifications.count()
        for notification in notifications:
            notification.mark_as_read()
        
        if request.headers.get('Content-Type') == 'application/json':
            return JsonResponse({'success': True, 'count': count})
        
        messages.success(request, f'Marked {count} notifications as read.')
    
    return redirect('notifications:list')


@login_required
def notification_preferences(request):
    """Manage user's notification preferences"""
    # Get user's deadline reminders
    reminders = DeadlineReminder.objects.filter(
        user=request.user
    ).select_related('project')
    
    if request.method == 'POST':
        # Update reminder preferences
        reminder_id = request.POST.get('reminder_id')
        if reminder_id:
            try:
                reminder = DeadlineReminder.objects.get(
                    id=reminder_id, 
                    user=request.user
                )
                
                # Update fields
                reminder.reminder_type = request.POST.get('reminder_type', reminder.reminder_type)
                reminder.days_before = int(request.POST.get('days_before', reminder.days_before))
                reminder.is_active = request.POST.get('is_active') == 'on'
                reminder.save()
                
                messages.success(request, 'Notification preferences updated.')
                
            except DeadlineReminder.DoesNotExist:
                messages.error(request, 'Reminder not found.')
            except ValueError:
                messages.error(request, 'Invalid days before value.')
        
        return redirect('notifications:preferences')
    
    context = {
        'reminders': reminders,
    }
    
    return render(request, 'notifications/preferences.html', context)


@login_required
def get_unread_count(request):
    """API endpoint to get unread notification count"""
    count = NotificationService.get_unread_count(request.user)
    return JsonResponse({'unread_count': count})
