from django.urls import path
from . import views

app_name = 'projects'

urlpatterns = [
    path('', views.project_list, name='list'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('create/', views.project_create, name='create'),
    path('<uuid:project_id>/', views.project_detail, name='detail'),
    path('<uuid:project_id>/edit/', views.project_edit, name='edit'),
    path('<uuid:project_id>/members/', views.project_members, name='members'),
    
    # Invitation acceptance URLs
    path('invitations/accept/<uuid:invitation_id>/', views.accept_invitation, name='accept_invitation'),
    path('invitations/decline/<uuid:invitation_id>/', views.decline_invitation, name='decline_invitation'),
    
    # AJAX endpoints for member management
    path('ajax/member/permissions/', views.update_member_permissions_ajax, name='update_member_permissions_ajax'),
    path('ajax/member/remove/', views.remove_member_ajax, name='remove_member_ajax'),
    path('ajax/member/get/', views.get_member_permissions_ajax, name='get_member_permissions_ajax'),
    path('ajax/invitation/cancel/', views.cancel_invitation_ajax, name='cancel_invitation_ajax'),
    path('ajax/invitation/resend/', views.resend_invitation_ajax, name='resend_invitation_ajax'),
]
