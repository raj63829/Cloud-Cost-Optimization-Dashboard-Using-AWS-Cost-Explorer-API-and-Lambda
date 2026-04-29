"""Authentication and authorization views."""

from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, LogoutView
from django.views.generic import CreateView
from django.contrib.auth.models import User
from django.urls import reverse_lazy
from django import forms


class CustomLoginView(LoginView):
    """Custom login view."""
    template_name = 'dashboard/login.html'
    redirect_authenticated_user = True
    
    def get_success_url(self):
        return reverse_lazy('dashboard')


class CustomLogoutView(LogoutView):
    """Custom logout view."""
    next_page = 'login'


class UserRegistrationForm(forms.ModelForm):
    """Form for user registration."""
    password = forms.CharField(
        widget=forms.PasswordInput(),
        label='Password',
        min_length=8
    )
    password_confirm = forms.CharField(
        widget=forms.PasswordInput(),
        label='Confirm Password',
        min_length=8
    )
    
    class Meta:
        model = User
        fields = ['username', 'email', 'first_name', 'last_name']
    
    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get('password')
        password_confirm = cleaned_data.get('password_confirm')
        
        if password and password_confirm:
            if password != password_confirm:
                raise forms.ValidationError('Passwords do not match!')
        
        return cleaned_data


class UserRegistrationView(CreateView):
    """User registration view."""
    form_class = UserRegistrationForm
    template_name = 'dashboard/register.html'
    success_url = reverse_lazy('login')
    
    def form_valid(self, form):
        user = form.save(commit=False)
        user.set_password(form.cleaned_data['password'])
        user.save()
        return redirect('login')


@login_required(login_url='login')
def dashboard_view(request):
    """Dashboard view with login required."""
    return render(request, 'dashboard/index.html')
