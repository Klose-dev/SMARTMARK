from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_protect
from django.contrib.auth.models import User
from django.utils import timezone
from django.core.exceptions import ObjectDoesNotExist
from .models import UserProfile, LoginAttempt
import logging
from datetime import timedelta

logger = logging.getLogger(__name__)


def get_client_ip(request):
    """Extract client IP address from request"""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip


def check_rate_limit(ip_address, username, attempts_limit=5, time_window_minutes=30):
    """Check if IP/username combination has exceeded rate limit"""
    time_threshold = timezone.now() - timedelta(minutes=time_window_minutes)
    
    # Count failed attempts from this IP for this username in last N minutes
    recent_attempts = LoginAttempt.objects.filter(
        username=username,
        ip_address=ip_address,
        status='failed',
        timestamp__gte=time_threshold
    ).count()
    
    return recent_attempts >= attempts_limit


@csrf_protect
@require_http_methods(["GET", "POST"])
def login_view(request):
    """Custom login view with security controls"""
    
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '').strip()
        
        # Get client information
        client_ip = get_client_ip(request)
        user_agent = request.META.get('HTTP_USER_AGENT', '')
        
        # Input validation
        if not username or not password:
            messages.error(request, 'Username and password are required.')
            LoginAttempt.log_attempt(
                username=username or 'unknown',
                ip_address=client_ip,
                user_agent=user_agent,
                status='failed',
                error_message='Empty credentials'
            )
            return render(request, 'auth/login.html')
        
        # Rate limiting check
        if check_rate_limit(client_ip, username, attempts_limit=10, time_window_minutes=15):
            messages.error(request, 'Too many login attempts your account is suspended. Please try again later.')
            LoginAttempt.log_attempt(
                username=username,
                ip_address=client_ip,
                user_agent=user_agent,
                status='rate_limit',
                error_message='Rate limit exceeded'
            )
            logger.warning(f"Rate limit exceeded for {username} from IP {client_ip}")
            return render(request, 'auth/login.html')
        
        try:
            # Check if user exists
            user = User.objects.get(username=username)
        except User.DoesNotExist:
            user = None
        
        # Check account suspension status
        security_profile = None
        if user:
            try:
                security_profile = user.security_profile
            except ObjectDoesNotExist:
                security_profile = None

            if security_profile and getattr(security_profile, 'is_account_suspended', False):
                messages.error(
                    request,
                    f'Account suspended: {security_profile.suspension_reason}. '
                    f'Try again after {security_profile.suspended_until.strftime("%Y-%m-%d %H:%M")} UTC'
                )
                LoginAttempt.log_attempt(
                    username=username,
                    user=user,
                    ip_address=client_ip,
                    user_agent=user_agent,
                    status='suspended',
                    error_message='Account suspended'
                )
                logger.warning(f"Login attempt on suspended account: {username}")
                return render(request, 'auth/login.html')
        
        # Authenticate user
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            # Successful login
            login(request, user)
            
            # Record successful login if profile exists
            if security_profile:
                try:
                    security_profile.record_successful_login()
                except Exception:
                    logger.exception(f"Failed to record successful login for {username}")
            
            LoginAttempt.log_attempt(
                username=username,
                user=user,
                ip_address=client_ip,
                user_agent=user_agent,
                status='success'
            )
            
            logger.info(f"Successful login for user: {username} from IP: {client_ip}")
            messages.success(request, f'Welcome back, {user.first_name or username}!')
            
            # Redirect to next or dashboard
            next_page = request.GET.get('next', 'dashboard')
            return redirect(next_page)
        
        else:
            # Failed login
            messages.error(request, 'Invalid username or password.')
            
            if user and security_profile:
                # Record failed attempt for user account
                try:
                    security_profile.record_failed_login()
                except Exception:
                    logger.exception(f"Failed to record failed login for {username}")

                remaining_attempts = 5 - getattr(security_profile, 'failed_login_attempts', 0)
                if remaining_attempts > 0 and getattr(security_profile, 'failed_login_attempts', 0) < 5:
                    messages.warning(request, f'Failed login attempt. {remaining_attempts} attempts remaining before account suspension.')
            
            LoginAttempt.log_attempt(
                username=username,
                user=user,
                ip_address=client_ip,
                user_agent=user_agent,
                status='failed',
                error_message='Invalid credentials'
            )
            
            logger.warning(f"Failed login attempt for {username} from IP: {client_ip}")
            return render(request, 'auth/login.html')
    
    # GET request - show login form
    if request.user.is_authenticated:
        return redirect('dashboard')
    
    return render(request, 'auth/login.html')


@login_required
def logout_view(request):
    """Custom logout view"""
    logout(request)
    messages.success(request, 'Logged out successfully.')
    return redirect('login')
