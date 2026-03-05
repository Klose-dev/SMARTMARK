from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta
import logging

logger = logging.getLogger(__name__)


class UserProfile(models.Model):
    """Extended User Profile for security management"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='security_profile')
    
    # Account suspension tracking
    is_suspended = models.BooleanField(default=False, help_text="Account is locked/suspended")
    suspension_reason = models.CharField(max_length=255, blank=True, help_text="Reason for suspension")
    suspended_until = models.DateTimeField(null=True, blank=True, help_text="Temporary suspension until this time")
    
    # Failed login tracking
    failed_login_attempts = models.IntegerField(default=0, help_text="Number of failed login attempts")
    last_failed_login = models.DateTimeField(null=True, blank=True)
    last_successful_login = models.DateTimeField(null=True, blank=True)
    
    # Security information
    login_ip_whitelist = models.TextField(blank=True, help_text="Comma-separated list of allowed IPs")
    require_ip_verification = models.BooleanField(default=False, help_text="Require login from whitelisted IPs only")
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'User Security Profile'
        verbose_name_plural = 'User Security Profiles'
    
    def __str__(self):
        return f"Security Profile - {self.user.username}"
    
    @property
    def is_account_suspended(self):
        """Check if account is currently suspended"""
        if not self.is_suspended:
            return False
            
        # Check if it's a temporary suspension that has expired
        if self.suspended_until and timezone.now() > self.suspended_until:
            self.is_suspended = False
            self.suspended_until = None
            self.save(update_fields=['is_suspended', 'suspended_until'])
            return False
            
        return self.is_suspended
    
    def record_failed_login(self):
        """Record a failed login attempt and suspend if necessary"""
        self.failed_login_attempts += 1
        self.last_failed_login = timezone.now()
        
        # Suspend account after 5 failed attempts
        if self.failed_login_attempts >= 5:
            self.is_suspended = True
            self.suspended_until = timezone.now() + timedelta(hours=1)  # 1 hour suspension
            self.suspension_reason = "Account suspended due to 5 failed login attempts"
            logger.warning(f"Account {self.user.username} suspended due to failed login attempts")
        
        self.save()
    
    def record_successful_login(self):
        """Reset failed attempts on successful login"""
        self.failed_login_attempts = 0
        self.last_successful_login = timezone.now()
        self.save()
    
    def reset_failed_attempts(self):
        """Reset failed login attempts"""
        self.failed_login_attempts = 0
        self.save()
    
    def unlock_account(self):
        """Manually unlock a suspended account"""
        self.is_suspended = False
        self.suspended_until = None
        self.failed_login_attempts = 0
        self.suspension_reason = ""
        self.save()


class LoginAttempt(models.Model):
    """Log of all login attempts (successful and failed)"""
    
    ATTEMPT_STATUS_CHOICES = [
        ('success', 'Successful'),
        ('failed', 'Failed - Invalid Credentials'),
        ('suspended', 'Failed - Account Suspended'),
        ('ip_blocked', 'Failed - IP Blocked'),
        ('rate_limit', 'Failed - Rate Limited'),
    ]
    
    username = models.CharField(max_length=150, db_index=True)
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='login_attempts')
    
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    
    status = models.CharField(max_length=20, choices=ATTEMPT_STATUS_CHOICES, default='failed')
    error_message = models.CharField(max_length=255, blank=True)
    
    timestamp = models.DateTimeField(auto_now_add=True, db_index=True)
    
    class Meta:
        ordering = ['-timestamp']
        verbose_name = 'Login Attempt'
        verbose_name_plural = 'Login Attempts'
        indexes = [
            models.Index(fields=['username', '-timestamp']),
            models.Index(fields=['user', '-timestamp']),
            models.Index(fields=['ip_address', '-timestamp']),
            models.Index(fields=['status', '-timestamp']),
        ]
    
    def __str__(self):
        return f"{self.username} - {self.status} - {self.timestamp}"
    
    @staticmethod
    def log_attempt(username, user=None, ip_address=None, user_agent=None, status='failed', error_message=''):
        """Static method to log a login attempt"""
        return LoginAttempt.objects.create(
            username=username,
            user=user,
            ip_address=ip_address,
            user_agent=user_agent,
            status=status,
            error_message=error_message
        )
    
    @staticmethod
    def get_recent_attempts(username, minutes=30):
        """Get login attempts from last N minutes"""
        time_threshold = timezone.now() - timedelta(minutes=minutes)
        return LoginAttempt.objects.filter(
            username=username,
            timestamp__gte=time_threshold
        )


class IPWhitelist(models.Model):
    """IP addresses allowed for specific users"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='ip_whitelists')
    ip_address = models.GenericIPAddressField()
    description = models.CharField(max_length=255, blank=True, help_text="e.g., Office, Home")
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ('user', 'ip_address')
        verbose_name = 'IP Whitelist Entry'
        verbose_name_plural = 'IP Whitelist Entries'
    
    def __str__(self):
        return f"{self.user.username} - {self.ip_address}"
