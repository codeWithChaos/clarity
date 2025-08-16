import json
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.contrib.auth import get_user_model
from django.utils import timezone
from .models import ChatRoom, ChatMessage, UserChatStatus, ChatMessageRead
from projects.models import Project
import uuid

User = get_user_model()


class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.room_id = self.scope['url_route']['kwargs']['room_id']
        self.room_group_name = f'chat_{self.room_id}'
        self.user = self.scope['user']
        
        # Check if user is authenticated and can access the room
        if not self.user.is_authenticated:
            await self.close()
            return
        
        can_access = await self.check_room_access()
        if not can_access:
            await self.close()
            return
        
        # Join room group
        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name
        )
        
        await self.accept()
        
        # Update user status to online
        await self.update_user_status('ONLINE')
        
        # Notify others that user joined
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'user_status_update',
                'user_id': str(self.user.id),
                'username': self.user.get_full_name() or self.user.username,
                'status': 'ONLINE',
                'message': 'joined the chat'
            }
        )

    async def disconnect(self, close_code):
        if hasattr(self, 'room_group_name'):
            # Update user status to offline
            await self.update_user_status('OFFLINE')
            
            # Notify others that user left
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    'type': 'user_status_update',
                    'user_id': str(self.user.id),
                    'username': self.user.get_full_name() or self.user.username,
                    'status': 'OFFLINE',
                    'message': 'left the chat'
                }
            )
            
            # Leave room group
            await self.channel_layer.group_discard(
                self.room_group_name,
                self.channel_name
            )

    async def receive(self, text_data):
        try:
            text_data_json = json.loads(text_data)
            message_type = text_data_json.get('type', 'chat_message')
            
            if message_type == 'chat_message':
                await self.handle_chat_message(text_data_json)
            elif message_type == 'typing_indicator':
                await self.handle_typing_indicator(text_data_json)
            elif message_type == 'mark_as_read':
                await self.handle_mark_as_read(text_data_json)
                
        except json.JSONDecodeError:
            await self.send(text_data=json.dumps({
                'error': 'Invalid JSON format'
            }))

    async def handle_chat_message(self, data):
        content = data.get('message', '').strip()
        reply_to_id = data.get('reply_to')
        mentions = data.get('mentions', [])
        
        if not content:
            return
        
        # Save message to database
        message = await self.save_message(content, reply_to_id, mentions)
        
        if message:
            # Send message to room group
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    'type': 'chat_message',
                    'message_id': str(message.id),
                    'content': message.content,
                    'sender_id': str(message.sender.id),
                    'sender_name': message.sender.get_full_name() or message.sender.username,
                    'sender_avatar': getattr(message.sender, 'avatar', {}).get('url', '') if hasattr(message.sender, 'avatar') else '',
                    'timestamp': message.created_at.isoformat(),
                    'reply_to': str(message.reply_to.id) if message.reply_to else None,
                    'mentions': [str(uid) for uid in mentions],
                    'message_type': message.message_type
                }
            )

    async def handle_typing_indicator(self, data):
        is_typing = data.get('is_typing', False)
        
        # Send typing indicator to room group (excluding sender)
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'typing_indicator',
                'user_id': str(self.user.id),
                'username': self.user.get_full_name() or self.user.username,
                'is_typing': is_typing
            }
        )

    async def handle_mark_as_read(self, data):
        message_id = data.get('message_id')
        if message_id:
            await self.mark_message_as_read(message_id)

    # Receive message from room group
    async def chat_message(self, event):
        # Don't send message back to sender
        if event['sender_id'] != str(self.user.id):
            await self.send(text_data=json.dumps({
                'type': 'chat_message',
                'message_id': event['message_id'],
                'content': event['content'],
                'sender_id': event['sender_id'],
                'sender_name': event['sender_name'],
                'sender_avatar': event['sender_avatar'],
                'timestamp': event['timestamp'],
                'reply_to': event['reply_to'],
                'mentions': event['mentions'],
                'message_type': event['message_type']
            }))

    async def user_status_update(self, event):
        # Don't send status update back to the user who triggered it
        if event['user_id'] != str(self.user.id):
            await self.send(text_data=json.dumps({
                'type': 'user_status_update',
                'user_id': event['user_id'],
                'username': event['username'],
                'status': event['status'],
                'message': event['message']
            }))

    async def typing_indicator(self, event):
        # Don't send typing indicator back to sender
        if event['user_id'] != str(self.user.id):
            await self.send(text_data=json.dumps({
                'type': 'typing_indicator',
                'user_id': event['user_id'],
                'username': event['username'],
                'is_typing': event['is_typing']
            }))

    @database_sync_to_async
    def check_room_access(self):
        try:
            room = ChatRoom.objects.select_related('project').get(id=self.room_id)
            return room.can_access_chat(self.user)
        except ChatRoom.DoesNotExist:
            return False

    @database_sync_to_async
    def save_message(self, content, reply_to_id=None, mentions=None):
        try:
            room = ChatRoom.objects.get(id=self.room_id)
            
            reply_to = None
            if reply_to_id:
                try:
                    reply_to = ChatMessage.objects.get(id=reply_to_id, room=room)
                except ChatMessage.DoesNotExist:
                    pass
            
            message = ChatMessage.objects.create(
                room=room,
                sender=self.user,
                content=content,
                reply_to=reply_to,
                message_type='TEXT'
            )
            
            # Add mentions
            if mentions:
                mentioned_users = User.objects.filter(id__in=mentions)
                message.mentions.set(mentioned_users)
            
            return message
        except Exception as e:
            print(f"Error saving message: {e}")
            return None

    @database_sync_to_async
    def update_user_status(self, status):
        try:
            room = ChatRoom.objects.get(id=self.room_id)
            user_status, created = UserChatStatus.objects.get_or_create(
                user=self.user,
                defaults={'status': status, 'current_room': room}
            )
            user_status.status = status
            user_status.current_room = room if status == 'ONLINE' else None
            user_status.last_seen = timezone.now()
            user_status.save()
        except Exception as e:
            print(f"Error updating user status: {e}")

    @database_sync_to_async
    def mark_message_as_read(self, message_id):
        try:
            message = ChatMessage.objects.get(id=message_id)
            ChatMessageRead.objects.get_or_create(
                message=message,
                user=self.user
            )
        except Exception as e:
            print(f"Error marking message as read: {e}")
