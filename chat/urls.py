from django.urls import path
from . import views

app_name = 'chat'

urlpatterns = [
    # Main chat room view
    path('project/<uuid:project_id>/', views.project_chat, name='project_chat'),
    
    # API endpoints for chat functionality
    path('room/<uuid:room_id>/messages/', views.get_messages, name='get_messages'),
    path('room/<uuid:room_id>/send/', views.send_message, name='send_message'),
    path('room/<uuid:room_id>/upload/', views.upload_file, name='upload_file'),
    path('room/<uuid:room_id>/users/', views.get_online_users, name='get_online_users'),
    path('room/<uuid:room_id>/read/', views.mark_messages_read, name='mark_messages_read'),
]
