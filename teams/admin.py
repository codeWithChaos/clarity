from django.contrib import admin
from .models import Team, TeamMembership, TeamInvitation, TeamProject


class TeamMembershipInline(admin.TabularInline):
    model = TeamMembership
    extra = 0
    readonly_fields = ('joined_at',)


class TeamProjectInline(admin.TabularInline):
    model = TeamProject
    extra = 0
    readonly_fields = ('assigned_at', 'assigned_by')


@admin.register(Team)
class TeamAdmin(admin.ModelAdmin):
    list_display = ('name', 'owner', 'get_member_count', 'is_public', 'created_at')
    list_filter = ('is_public', 'created_at')
    search_fields = ('name', 'description', 'owner__email')
    readonly_fields = ('id', 'created_at', 'updated_at')
    inlines = [TeamMembershipInline, TeamProjectInline]
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'description', 'owner')
        }),
        ('Team Settings', {
            'fields': ('is_public', 'max_members', 'color', 'avatar')
        }),
        ('Metadata', {
            'fields': ('id', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(TeamMembership)
class TeamMembershipAdmin(admin.ModelAdmin):
    list_display = ('user', 'team', 'role', 'joined_at')
    list_filter = ('role', 'joined_at')
    search_fields = ('user__email', 'team__name')
    readonly_fields = ('joined_at',)


@admin.register(TeamInvitation)
class TeamInvitationAdmin(admin.ModelAdmin):
    list_display = ('email', 'team', 'invited_by', 'status', 'created_at', 'expires_at')
    list_filter = ('status', 'role', 'created_at')
    search_fields = ('email', 'team__name', 'invited_by__email')
    readonly_fields = ('id', 'created_at', 'responded_at')


@admin.register(TeamProject)
class TeamProjectAdmin(admin.ModelAdmin):
    list_display = ('team', 'project', 'assigned_by', 'assigned_at')
    list_filter = ('assigned_at',)
    search_fields = ('team__name', 'project__name')
    readonly_fields = ('assigned_at',)
