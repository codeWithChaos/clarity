from django import forms
from django.contrib.auth import get_user_model
from .models import Task, Column, TaskComment, TaskTag

User = get_user_model()


class TaskForm(forms.ModelForm):
    """
    Form for creating and editing tasks
    """
    title = forms.CharField(
        max_length=200,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Task title'
        })
    )
    description = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 4,
            'placeholder': 'Describe the task...'
        })
    )
    assignee = forms.ModelChoiceField(
        queryset=User.objects.none(),
        required=False,
        empty_label='Select assignee',
        widget=forms.Select(attrs={
            'class': 'form-select'
        })
    )
    priority = forms.ChoiceField(
        choices=Task.PRIORITY_CHOICES,
        widget=forms.Select(attrs={
            'class': 'form-select'
        })
    )
    due_date = forms.DateTimeField(
        required=False,
        widget=forms.DateTimeInput(attrs={
            'class': 'form-control',
            'type': 'datetime-local'
        })
    )
    story_points = forms.IntegerField(
        required=False,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'min': 1,
            'max': 100
        })
    )
    estimated_hours = forms.DecimalField(
        required=False,
        max_digits=5,
        decimal_places=2,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'step': 0.5,
            'min': 0
        })
    )
    tags = forms.ModelMultipleChoiceField(
        queryset=TaskTag.objects.all(),
        required=False,
        widget=forms.CheckboxSelectMultiple(attrs={
            'class': 'form-check-input'
        })
    )
    
    class Meta:
        model = Task
        fields = ['title', 'description', 'assignee', 'priority', 'due_date', 'story_points', 'estimated_hours', 'tags']
    
    def __init__(self, *args, **kwargs):
        project = kwargs.pop('project', None)
        super().__init__(*args, **kwargs)
        
        if project:
            # Limit assignee choices to project members
            self.fields['assignee'].queryset = project.members.all()


class ColumnForm(forms.ModelForm):
    """
    Form for creating and editing columns
    """
    name = forms.CharField(
        max_length=100,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Column name'
        })
    )
    color = forms.CharField(
        max_length=7,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'type': 'color'
        })
    )
    wip_limit = forms.IntegerField(
        required=False,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'min': 1,
            'placeholder': 'WIP limit (optional)'
        })
    )
    is_done_column = forms.BooleanField(
        required=False,
        widget=forms.CheckboxInput(attrs={
            'class': 'form-check-input'
        })
    )
    
    class Meta:
        model = Column
        fields = ['name', 'color', 'wip_limit', 'is_done_column']


class TaskCommentForm(forms.ModelForm):
    """
    Form for adding comments to tasks
    """
    content = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 3,
            'placeholder': 'Add a comment...'
        })
    )
    
    class Meta:
        model = TaskComment
        fields = ['content']


class TaskTagForm(forms.ModelForm):
    """
    Form for creating and editing task tags
    """
    name = forms.CharField(
        max_length=50,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Tag name'
        })
    )
    color = forms.CharField(
        max_length=7,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'type': 'color'
        })
    )
    description = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 2,
            'placeholder': 'Tag description (optional)...'
        })
    )
    
    class Meta:
        model = TaskTag
        fields = ['name', 'color', 'description']


class TaskFilterForm(forms.Form):
    """
    Form for filtering tasks
    """
    search = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Search tasks...'
        })
    )
    assignee = forms.ModelChoiceField(
        queryset=User.objects.none(),
        required=False,
        empty_label='All assignees',
        widget=forms.Select(attrs={
            'class': 'form-select'
        })
    )
    priority = forms.ChoiceField(
        choices=[('', 'All priorities')] + Task.PRIORITY_CHOICES,
        required=False,
        widget=forms.Select(attrs={
            'class': 'form-select'
        })
    )
    status = forms.ChoiceField(
        choices=[('', 'All statuses')] + Task.STATUS_CHOICES,
        required=False,
        widget=forms.Select(attrs={
            'class': 'form-select'
        })
    )
    tags = forms.ModelMultipleChoiceField(
        queryset=TaskTag.objects.all(),
        required=False,
        widget=forms.CheckboxSelectMultiple(attrs={
            'class': 'form-check-input'
        })
    )
    
    def __init__(self, *args, **kwargs):
        project = kwargs.pop('project', None)
        super().__init__(*args, **kwargs)
        
        if project:
            # Limit assignee choices to project members
            self.fields['assignee'].queryset = project.members.all()
