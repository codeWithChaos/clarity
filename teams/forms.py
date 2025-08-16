from django import forms
from django.utils import timezone
from .models import Team, TeamInvitation, TeamMembership


class TeamForm(forms.ModelForm):
    """
    Form for creating and editing teams
    """
    name = forms.CharField(
        max_length=200,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter team name'
        })
    )
    description = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 3,
            'placeholder': 'Describe your team...'
        })
    )
    is_public = forms.BooleanField(
        required=False,
        widget=forms.CheckboxInput(attrs={
            'class': 'form-check-input'
        }),
        help_text='Allow anyone to join this team'
    )
    max_members = forms.IntegerField(
        required=False,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'min': 1,
            'placeholder': 'No limit'
        }),
        help_text='Maximum number of team members (optional)'
    )
    color = forms.CharField(
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'type': 'color'
        })
    )
    
    class Meta:
        model = Team
        fields = ['name', 'description', 'is_public', 'max_members', 'color', 'avatar']
        widgets = {
            'avatar': forms.FileInput(attrs={'class': 'form-control'})
        }


class TeamInvitationForm(forms.ModelForm):
    """
    Form for inviting users to teams
    """
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'user@example.com'
        })
    )
    role = forms.ChoiceField(
        choices=TeamMembership.ROLE_CHOICES,
        widget=forms.Select(attrs={
            'class': 'form-select'
        })
    )
    message = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 3,
            'placeholder': 'Optional invitation message...'
        })
    )
    
    class Meta:
        model = TeamInvitation
        fields = ['email', 'role', 'message']
    
    def __init__(self, *args, **kwargs):
        self.team = kwargs.pop('team', None)
        super().__init__(*args, **kwargs)
    
    def clean_email(self):
        email = self.cleaned_data.get('email')
        
        if self.team:
            # Check if user is already a member
            if self.team.members.filter(email=email).exists():
                raise forms.ValidationError('This user is already a member of the team.')
            
            # Check if there's already a pending invitation
            if TeamInvitation.objects.filter(
                team=self.team,
                email=email,
                status='PENDING',
                expires_at__gt=timezone.now()
            ).exists():
                raise forms.ValidationError('An invitation has already been sent to this email.')
            
            # Check team member limit
            if not self.team.can_add_members():
                raise forms.ValidationError('This team has reached its maximum member limit.')
        
        return email


class TeamMembershipForm(forms.ModelForm):
    """
    Form for updating team membership details
    """
    role = forms.ChoiceField(
        choices=TeamMembership.ROLE_CHOICES,
        widget=forms.Select(attrs={
            'class': 'form-select'
        })
    )
    can_invite_members = forms.BooleanField(
        required=False,
        widget=forms.CheckboxInput(attrs={
            'class': 'form-check-input'
        })
    )
    can_manage_projects = forms.BooleanField(
        required=False,
        widget=forms.CheckboxInput(attrs={
            'class': 'form-check-input'
        })
    )
    can_edit_team = forms.BooleanField(
        required=False,
        widget=forms.CheckboxInput(attrs={
            'class': 'form-check-input'
        })
    )
    
    class Meta:
        model = TeamMembership
        fields = ['role', 'can_invite_members', 'can_manage_projects', 'can_edit_team']
