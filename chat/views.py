from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth import get_user_model
from django.http import JsonResponse, HttpResponseForbidden
from django.views.decorators.http import require_http_methods
from django.core.paginator import Paginator
from django.utils import timezone
from django.db.models import Q, Prefetch
from django.core.files.storage import default_storage
from django.core.files.base import ContentFile
import json
import re
import os

from projects.models import Project
from .models import ChatRoom, ChatMessage, ChatMessageRead, UserChatStatus

User = get_user_model()


@login_required
def project_chat(request, project_id):
    """
    Main chat view for a project
    """
    project = get_object_or_404(Project, id=project_id)
    
    # Check if user is a member of this project
    if not project.members.filter(id=request.user.id).exists():
        return HttpResponseForbidden("You don't have access to this project's chat.")
    
    # Check if project has enough members for chat
    if project.get_member_count() < 2:
        return render(request, 'chat/chat_unavailable.html', {
            'project': project,
            'message': 'Chat is only available for projects with 2 or more members.'
        })
    
    # Get or create chat room
    chat_room, created = ChatRoom.objects.get_or_create(
        project=project,
        defaults={'is_active': True}
    )
    
    # Update user's chat status
    user_status, created = UserChatStatus.objects.get_or_create(
        user=request.user,
        defaults={'status': 'ONLINE', 'current_room': chat_room}
    )
    user_status.status = 'ONLINE'
    user_status.current_room = chat_room
    user_status.save()
    
    context = {
        'project': project,
        'chat_room': chat_room,
        'room_id': str(chat_room.id),
        'user_id': request.user.id,
        'user_name': request.user.get_full_name() or request.user.username,
    }
    
    return render(request, 'chat/chat_room.html', context)


@login_required
@require_http_methods(["GET"])
def get_messages(request, room_id):
    """
    Get paginated messages for a chat room
    """
    chat_room = get_object_or_404(ChatRoom, id=room_id)
    
    # Check access
    if not chat_room.can_access_chat(request.user):
        return JsonResponse({'error': 'Access denied'}, status=403)
    
    page = request.GET.get('page', 1)
    page_size = 50
    
    messages = ChatMessage.objects.filter(room=chat_room).select_related(
        'sender', 'reply_to__sender'
    ).prefetch_related('mentions', 'read_receipts')
    
    paginator = Paginator(messages, page_size)
    page_obj = paginator.get_page(page)
    
    messages_data = []
    for message in page_obj:
        # Mark message as read
        ChatMessageRead.objects.get_or_create(
            message=message,
            user=request.user
        )
        
        message_data = {
            'id': str(message.id),
            'sender': {
                'id': message.sender.id,
                'name': message.sender.get_full_name() or message.sender.username,
                'avatar': message.sender.profile_image.url if hasattr(message.sender, 'profile_image') and message.sender.profile_image else None,
            },
            'content': message.content,
            'message_type': message.message_type,
            'created_at': message.created_at.isoformat(),
            'is_edited': message.is_edited,
            'file_attachment': message.file_attachment.url if message.file_attachment else None,
            'file_name': message.file_name,
            'file_size': message.file_size,
            'is_image': message.is_image(),
            'is_document': message.is_document(),
            'mentions': [user.id for user in message.mentions.all()],
            'read_by': list(message.read_receipts.values_list('user__id', flat=True)),
            'reply_to': None
        }
        
        if message.reply_to:
            message_data['reply_to'] = {
                'id': str(message.reply_to.id),
                'sender_name': message.reply_to.sender.get_full_name() or message.reply_to.sender.username,
                'content': message.reply_to.content[:100] + '...' if len(message.reply_to.content) > 100 else message.reply_to.content,
            }
        
        messages_data.append(message_data)
    
    return JsonResponse({
        'messages': messages_data,
        'has_next': page_obj.has_next(),
        'has_previous': page_obj.has_previous(),
        'page': page_obj.number,
        'total_pages': paginator.num_pages,
    })


@login_required
@require_http_methods(["POST"])
def send_message(request, room_id):
    """
    Send a new message to a chat room
    """
    chat_room = get_object_or_404(ChatRoom, id=room_id)
    
    # Check access
    if not chat_room.can_access_chat(request.user):
        return JsonResponse({'error': 'Access denied'}, status=403)
    
    try:
        data = json.loads(request.body)
        content = data.get('content', '').strip()
        reply_to_id = data.get('reply_to')
        
        if not content and not request.FILES.get('file'):
            return JsonResponse({'error': 'Message content or file is required'}, status=400)
        
        # Create message
        message = ChatMessage.objects.create(
            room=chat_room,
            sender=request.user,
            content=content,
            message_type='TEXT'
        )
        
        # Handle reply
        if reply_to_id:
            try:
                reply_to_message = ChatMessage.objects.get(id=reply_to_id, room=chat_room)
                message.reply_to = reply_to_message
                message.save()
            except ChatMessage.DoesNotExist:
                pass
        
        # Handle mentions
        mention_pattern = r'@(\w+)'
        mentioned_usernames = re.findall(mention_pattern, content)
        if mentioned_usernames:
            mentioned_users = User.objects.filter(
                username__in=mentioned_usernames,
                id__in=chat_room.project.members.values_list('id', flat=True)
            )
            message.mentions.set(mentioned_users)
        
        # Mark as read by sender
        ChatMessageRead.objects.create(message=message, user=request.user)
        
        return JsonResponse({
            'success': True,
            'message_id': str(message.id)
        })
        
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@login_required
@require_http_methods(["POST"])
def upload_file(request, room_id):
    """
    Upload a file to chat room
    """
    chat_room = get_object_or_404(ChatRoom, id=room_id)
    
    # Check access
    if not chat_room.can_access_chat(request.user):
        return JsonResponse({'error': 'Access denied'}, status=403)
    
    if 'file' not in request.FILES:
        return JsonResponse({'error': 'No file provided'}, status=400)
    
    file = request.FILES['file']
    
    # Validate file size (max 10MB)
    if file.size > 10 * 1024 * 1024:
        return JsonResponse({'error': 'File size too large. Maximum 10MB allowed.'}, status=400)
    
    # Validate file type
    allowed_extensions = ['.jpg', '.jpeg', '.png', '.gif', '.pdf', '.doc', '.docx', '.txt', '.zip']
    file_extension = os.path.splitext(file.name)[1].lower()
    if file_extension not in allowed_extensions:
        return JsonResponse({'error': 'File type not allowed'}, status=400)
    
    try:
        # Create message with file
        message = ChatMessage.objects.create(
            room=chat_room,
            sender=request.user,
            content=request.POST.get('content', f"Shared a file: {file.name}"),
            message_type='FILE',
            file_attachment=file
        )
        
        # Mark as read by sender
        ChatMessageRead.objects.create(message=message, user=request.user)
        
        return JsonResponse({
            'success': True,
            'message_id': str(message.id),
            'file_url': message.file_attachment.url,
            'file_name': message.file_name
        })
        
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@login_required
@require_http_methods(["GET"])
def get_online_users(request, room_id):
    """
    Get list of online users in the chat room
    """
    chat_room = get_object_or_404(ChatRoom, id=room_id)
    
    # Check access
    if not chat_room.can_access_chat(request.user):
        return JsonResponse({'error': 'Access denied'}, status=403)
    
    # Get project members with their chat status
    project_members = chat_room.project.members.select_related('chat_status')
    
    users_data = []
    for member in project_members:
        status = getattr(member, 'chat_status', None)
        is_online = False
        
        if status:
            is_online = status.is_online() and status.current_room == chat_room
        
        users_data.append({
            'id': member.id,
            'name': member.get_full_name() or member.username,
            'username': member.username,
            'is_online': is_online,
            'last_seen': status.last_seen.isoformat() if status and status.last_seen else None,
        })
    
    return JsonResponse({'users': users_data})


@login_required
@require_http_methods(["POST"])
def mark_messages_read(request, room_id):
    """
    Mark messages as read up to a specific message
    """
    chat_room = get_object_or_404(ChatRoom, id=room_id)
    
    # Check access
    if not chat_room.can_access_chat(request.user):
        return JsonResponse({'error': 'Access denied'}, status=403)
    
    try:
        data = json.loads(request.body)
        message_id = data.get('message_id')
        
        if not message_id:
            return JsonResponse({'error': 'Message ID required'}, status=400)
        
        message = get_object_or_404(ChatMessage, id=message_id, room=chat_room)
        
        # Mark all messages up to this one as read
        unread_messages = ChatMessage.objects.filter(
            room=chat_room,
            created_at__lte=message.created_at
        ).exclude(
            read_receipts__user=request.user
        )
        
        read_receipts = [
            ChatMessageRead(message=msg, user=request.user)
            for msg in unread_messages
        ]
        
        ChatMessageRead.objects.bulk_create(read_receipts, ignore_conflicts=True)
        
        return JsonResponse({'success': True})
        
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)
