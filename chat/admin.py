from django.contrib import admin
from .models import ChatRoom, ChatMessage, ChatMessageRead, UserChatStatus


@admin.register(ChatRoom)
class ChatRoomAdmin(admin.ModelAdmin):
    list_display = ['project', 'is_active', 'get_member_count', 'created_at']
    list_filter = ['is_active', 'created_at']
    search_fields = ['project__name']
    readonly_fields = ['id', 'created_at', 'updated_at']


@admin.register(ChatMessage)
class ChatMessageAdmin(admin.ModelAdmin):
    list_display = ['sender', 'room', 'message_type', 'content_preview', 'created_at']
    list_filter = ['message_type', 'created_at', 'is_edited']
    search_fields = ['content', 'sender__username', 'sender__email']
    readonly_fields = ['id', 'created_at', 'updated_at']
    raw_id_fields = ['sender', 'reply_to', 'mentions']
    
    def content_preview(self, obj):
        return obj.content[:50] + '...' if len(obj.content) > 50 else obj.content
    content_preview.short_description = 'Content Preview'


@admin.register(ChatMessageRead)
class ChatMessageReadAdmin(admin.ModelAdmin):
    list_display = ['user', 'message', 'read_at']
    list_filter = ['read_at']
    search_fields = ['user__username', 'user__email']
    readonly_fields = ['read_at']


@admin.register(UserChatStatus)
class UserChatStatusAdmin(admin.ModelAdmin):
    list_display = ['user', 'status', 'current_room', 'last_seen']
    list_filter = ['status', 'last_seen']
    search_fields = ['user__username', 'user__email']
    readonly_fields = ['last_seen']
