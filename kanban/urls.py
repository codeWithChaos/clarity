from django.urls import path
from . import views

app_name = 'kanban'

urlpatterns = [
    path('board/<uuid:board_id>/', views.board_view, name='board'),
    path('task/<uuid:task_id>/', views.task_detail, name='task_detail'),
    path('api/task/move/', views.move_task_ajax, name='move_task_ajax'),
    path('api/task/create/', views.create_task_ajax, name='create_task_ajax'),
    path('api/task/update/', views.update_task_ajax, name='update_task_ajax'),
    path('api/task/delete/', views.delete_task_ajax, name='delete_task_ajax'),
    path('api/column/create/', views.create_column_ajax, name='create_column_ajax'),
    path('api/column/update/', views.update_column_ajax, name='update_column_ajax'),
    path('api/column/delete/', views.delete_column_ajax, name='delete_column_ajax'),
]
