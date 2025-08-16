from django.urls import path
from . import views

app_name = 'teams'

urlpatterns = [
    # Team listing and details
    path('', views.team_list, name='list'),
    path('<uuid:team_id>/', views.team_detail, name='detail'),
    
    # Team management
    path('create/', views.team_create, name='create'),
    path('<uuid:team_id>/edit/', views.team_edit, name='edit'),
    
    # Team membership
    path('<uuid:team_id>/members/', views.team_members, name='members'),
    path('<uuid:team_id>/join/', views.team_join, name='join'),
    path('<uuid:team_id>/leave/', views.team_leave, name='leave'),
    
    # Team projects
    path('<uuid:team_id>/projects/', views.team_projects, name='projects'),
    path('<uuid:team_id>/projects/<uuid:project_id>/assign/', views.assign_project_to_team, name='assign_project'),
    path('<uuid:team_id>/projects/unassign/', views.unassign_project, name='unassign_project'),
    
    # Team member management AJAX endpoints
    path('<uuid:team_id>/members/edit/', views.edit_member, name='edit_member'),
    path('<uuid:team_id>/members/remove/', views.remove_member, name='remove_member'),
    path('<uuid:team_id>/invitations/cancel/', views.cancel_invitation, name='cancel_invitation'),
]
