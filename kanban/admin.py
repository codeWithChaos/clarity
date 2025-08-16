from django.contrib import admin
from .models import Board, Column, Task, TaskTag, TaskComment, TaskAttachment, TaskActivity


class ColumnInline(admin.TabularInline):
    model = Column
    extra = 0
    readonly_fields = ('id', 'created_at')
    ordering = ['order']


@admin.register(Board)
class BoardAdmin(admin.ModelAdmin):
    list_display = ('name', 'project', 'is_default', 'is_archived', 'created_by', 'created_at')
    list_filter = ('is_default', 'is_archived', 'created_at')
    search_fields = ('name', 'project__name', 'description')
    readonly_fields = ('id', 'created_at', 'updated_at')
    inlines = [ColumnInline]


class TaskInline(admin.TabularInline):
    model = Task
    extra = 0
    readonly_fields = ('id', 'created_at')
    ordering = ['order']


@admin.register(Column)
class ColumnAdmin(admin.ModelAdmin):
    list_display = ('name', 'board', 'column_type', 'order', 'wip_limit', 'created_at')
    list_filter = ('column_type', 'is_done_column', 'created_at')
    search_fields = ('name', 'board__name')
    readonly_fields = ('id', 'created_at', 'updated_at')
    inlines = [TaskInline]


class TaskCommentInline(admin.TabularInline):
    model = TaskComment
    extra = 0
    readonly_fields = ('id', 'created_at')


class TaskAttachmentInline(admin.TabularInline):
    model = TaskAttachment
    extra = 0
    readonly_fields = ('id', 'uploaded_at')


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ('title', 'column', 'assignee', 'priority', 'status', 'due_date', 'created_at')
    list_filter = ('priority', 'status', 'created_at', 'due_date')
    search_fields = ('title', 'description', 'assignee__email', 'column__name')
    readonly_fields = ('id', 'created_at', 'updated_at')
    filter_horizontal = ('tags',)
    inlines = [TaskCommentInline, TaskAttachmentInline]
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('title', 'description', 'column', 'order')
        }),
        ('Assignment & Priority', {
            'fields': ('assignee', 'created_by', 'priority', 'status')
        }),
        ('Dates', {
            'fields': ('start_date', 'due_date', 'completed_at')
        }),
        ('Estimation', {
            'fields': ('story_points', 'estimated_hours')
        }),
        ('Tags', {
            'fields': ('tags',)
        }),
        ('Metadata', {
            'fields': ('id', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(TaskTag)
class TaskTagAdmin(admin.ModelAdmin):
    list_display = ('name', 'color', 'created_at')
    search_fields = ('name', 'description')
    readonly_fields = ('created_at',)


@admin.register(TaskComment)
class TaskCommentAdmin(admin.ModelAdmin):
    list_display = ('task', 'author', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('task__title', 'author__email', 'content')
    readonly_fields = ('id', 'created_at', 'updated_at')


@admin.register(TaskAttachment)
class TaskAttachmentAdmin(admin.ModelAdmin):
    list_display = ('filename', 'task', 'uploaded_by', 'file_size', 'uploaded_at')
    list_filter = ('content_type', 'uploaded_at')
    search_fields = ('filename', 'task__title', 'uploaded_by__email')
    readonly_fields = ('id', 'uploaded_at')


@admin.register(TaskActivity)
class TaskActivityAdmin(admin.ModelAdmin):
    list_display = ('task', 'user', 'action', 'created_at')
    list_filter = ('action', 'created_at')
    search_fields = ('task__title', 'user__email', 'description')
    readonly_fields = ('id', 'created_at')
