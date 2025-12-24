# landing/views.py
from django.shortcuts import render, redirect
from django.views.decorators.cache import cache_page

@cache_page(60 * 15)  # Cache for 15 minutes
def index(request):
    """Landing page view"""
    # If user is already logged in, redirect to dashboard
    if request.user.is_authenticated:
        return redirect('dashboard')
    
    return render(request, 'landing/index.html')


def redirect_to_login(request):
    """Redirect to login page"""
    return redirect('login')