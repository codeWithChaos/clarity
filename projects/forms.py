from django import forms
from django.utils import timezone
from .models import Project, ProjectInvitation, ProjectMembership


class ProjectForm(forms.ModelForm):
    """
    Form for creating and editing projects
    """
    name = forms.CharField(
        max_length=200,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter project name'
        })
    )
    description = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 4,
            'placeholder': 'Describe your project...'
        })
    )
    priority = forms.ChoiceField(
        choices=Project.PRIORITY_CHOICES,
        widget=forms.Select(attrs={
            'class': 'form-select'
        })
    )
    status = forms.ChoiceField(
        choices=Project.STATUS_CHOICES,
        widget=forms.Select(attrs={
            'class': 'form-select'
        })
    )
    start_date = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        })
    )
    due_date = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        })
    )
    color = forms.CharField(
        max_length=7,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'type': 'color',
            'style': 'width: 80px; height: 40px;'
        })
    )
    
    class Meta:
        model = Project
        fields = ['name', 'description', 'priority', 'status', 'start_date', 'due_date', 'color']
    
    def clean(self):
        cleaned_data = super().clean()
        start_date = cleaned_data.get('start_date')
        due_date = cleaned_data.get('due_date')
        
        if start_date and due_date and start_date > due_date:
            raise forms.ValidationError('Start date cannot be after due date.')
        
        return cleaned_data


class ProjectInvitationForm(forms.ModelForm):
    """
    Form for inviting users to projects
    """
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter email address'
        })
    )
    role = forms.ChoiceField(
        choices=ProjectMembership.ROLE_CHOICES,
        widget=forms.Select(attrs={
            'class': 'form-select'
        })
    )
    message = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 3,
            'placeholder': 'Add a personal message (optional)...'
        })
    )
    
    class Meta:
        model = ProjectInvitation
        fields = ['email', 'role', 'message']
    
    def __init__(self, *args, **kwargs):
        self.project = kwargs.pop('project', None)
        super().__init__(*args, **kwargs)
    
    def clean_email(self):
        email = self.cleaned_data.get('email')
        
        if self.project:
            # Check if user is already a member
            if self.project.members.filter(email=email).exists():
                raise forms.ValidationError('This user is already a member of the project.')
            
            # Check if there's already a pending invitation
            if ProjectInvitation.objects.filter(
                project=self.project,
                email=email,
                status='PENDING',
                expires_at__gt=timezone.now()
            ).exists():
                raise forms.ValidationError('An invitation has already been sent to this email.')
        
        return email


class ProjectMembershipForm(forms.ModelForm):
    """
    Form for updating project membership details
    """
    role = forms.ChoiceField(
        choices=ProjectMembership.ROLE_CHOICES,
        widget=forms.Select(attrs={
            'class': 'form-select'
        })
    )
    can_edit_project = forms.BooleanField(
        required=False,
        widget=forms.CheckboxInput(attrs={
            'class': 'form-check-input'
        })
    )
    can_manage_members = forms.BooleanField(
        required=False,
        widget=forms.CheckboxInput(attrs={
            'class': 'form-check-input'
        })
    )
    can_delete_tasks = forms.BooleanField(
        required=False,
        widget=forms.CheckboxInput(attrs={
            'class': 'form-check-input'
        })
    )
    can_create_columns = forms.BooleanField(
        required=False,
        widget=forms.CheckboxInput(attrs={
            'class': 'form-check-input'
        })
    )
    
    class Meta:
        model = ProjectMembership
        fields = ['role', 'can_edit_project', 'can_manage_members', 'can_delete_tasks', 'can_create_columns']
