from django.shortcuts import render, redirect
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.urls import reverse
from django.views.decorators.csrf import csrf_protect
from .models import CustomUser
from .forms import CustomUserCreationForm, CustomUserChangeForm, LoginForm


@csrf_protect
def login_view(request):
    """
    User login view
    """
    if request.user.is_authenticated:
        return redirect('projects:dashboard')
    
    if request.method == 'POST':
        form = LoginForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data['email']
            password = form.cleaned_data['password']
            user = authenticate(request, username=email, password=password)
            
            if user is not None:
                login(request, user)
                messages.success(request, f'Welcome back, {user.get_full_name()}!')
                
                # Check for pending invitation
                if 'pending_invitation' in request.session and 'invitation_token' in request.session:
                    invitation_id = request.session.pop('pending_invitation')
                    invitation_token = request.session.pop('invitation_token')
                    return redirect('projects:accept_invitation', invitation_id=invitation_id) + f'?token={invitation_token}'
                
                next_url = request.GET.get('next', 'projects:dashboard')
                return redirect(next_url)
            else:
                messages.error(request, 'Invalid email or password.')
    else:
        form = LoginForm()
    
    return render(request, 'auth/login.html', {'form': form})


@csrf_protect
def register_view(request):
    """
    User registration view
    """
    if request.user.is_authenticated:
        return redirect('projects:dashboard')
    
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f'Welcome to Clarity, {user.get_full_name()}!')
            
            # Check for pending invitation
            if 'pending_invitation' in request.session and 'invitation_token' in request.session:
                invitation_id = request.session.pop('pending_invitation')
                invitation_token = request.session.pop('invitation_token')
                return redirect('projects:accept_invitation', invitation_id=invitation_id) + f'?token={invitation_token}'
            
            return redirect('projects:dashboard')
    else:
        form = CustomUserCreationForm()
    
    return render(request, 'auth/register.html', {'form': form})


def logout_view(request):
    """
    User logout view
    """
    logout(request)
    messages.success(request, 'You have been logged out successfully.')
    return redirect('authentication:login')


@login_required
def profile_view(request):
    """
    User profile view
    """
    if request.method == 'POST':
        form = CustomUserChangeForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Your profile has been updated successfully.')
            return redirect('authentication:profile')
    else:
        form = CustomUserChangeForm(instance=request.user)
    
    return render(request, 'auth/profile.html', {'form': form})


@login_required
def settings_view(request):
    """
    User settings view
    """
    user = request.user
    
    if request.method == 'POST':
        # Update notification preferences
        user.email_notifications = 'email_notifications' in request.POST
        user.task_assignments = 'task_assignments' in request.POST
        user.project_updates = 'project_updates' in request.POST
        user.timezone = request.POST.get('timezone', 'UTC')
        user.save()
        
        messages.success(request, 'Your settings have been updated successfully.')
        return redirect('authentication:settings')
    
    return render(request, 'auth/settings.html', {'user': user})
