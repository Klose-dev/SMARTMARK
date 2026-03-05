from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.db.models import Q
from .models import UserProfile, LoginAttempt, IPWhitelist
import logging

logger = logging.getLogger(__name__)


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    """Admin interface for UserProfile"""
    
    list_display = [
        'user_link',
        'suspension_status',
        'failed_attempts_display',
        'last_failed_login',
        'last_successful_login'
    ]
    
    list_filter = [
        'is_suspended',
        'require_ip_verification',
        'created_at',
        'last_failed_login',
    ]
    
    search_fields = ['user__username', 'user__email', 'suspension_reason']
    
    fieldsets = (
        ('User Information', {
            'fields': ('user',)
        }),
        ('Account Suspension', {
            'fields': (
                'is_suspended',
                'suspension_reason',
                'suspended_until'
            )
        }),
        ('Failed Login Attempts', {
            'fields': (
                'failed_login_attempts',
                'last_failed_login'
            ),
            'classes': ('collapse',)
        }),
        ('Login Activity', {
            'fields': (
                'last_successful_login',
            ),
            'classes': ('collapse',)
        }),
        ('IP Security', {
            'fields': (
                'require_ip_verification',
                'login_ip_whitelist'
            ),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )
    
    readonly_fields = ['created_at', 'updated_at', 'last_failed_login', 'last_successful_login']
    
    actions = ['unlock_account', 'reset_failed_attempts', 'suspend_account']
    
    def user_link(self, obj):
        """Display user as clickable link"""
        url = reverse('admin:auth_user_change', args=[obj.user.id])
        return format_html('<a href="{}">{}</a>', url, obj.user.username)
    user_link.short_description = 'User'
    
    def suspension_status(self, obj):
        """Display suspension status with color"""
        if obj.is_account_suspended:
            return format_html(
                '<span style="color: red; font-weight: bold;">🔒 SUSPENDED</span>'
            )
        return format_html(
            '<span style="color: green; font-weight: bold;">✓ Active</span>'
        )
    suspension_status.short_description = 'Status'
    
    def failed_attempts_display(self, obj):
        """Display failed attempts with color coding"""
        attempts = obj.failed_login_attempts
        if attempts >= 5:
            color = 'red'
        elif attempts >= 3:
            color = 'orange'
        else:
            color = 'green'
        
        return format_html(
            '<span style="color: {}; font-weight: bold;">{}/5</span>',
            color,
            attempts
        )
    failed_attempts_display.short_description = 'Failed Attempts'
    
    def unlock_account(self, request, queryset):
        """Action to unlock suspended accounts"""
        count = 0
        for profile in queryset:
            if profile.is_suspended:
                profile.unlock_account()
                logger.info(f"Account {profile.user.username} unlocked by {request.user.username}")
                count += 1
        
        self.message_user(request, f'{count} account(s) unlocked successfully.')
    unlock_account.short_description = '🔓 Unlock selected accounts'
    
    def reset_failed_attempts(self, request, queryset):
        """Action to reset failed login attempts"""
        count = queryset.count()
        queryset.update(failed_login_attempts=0)
        logger.info(f"Failed attempts reset for {count} accounts by {request.user.username}")
        self.message_user(request, f'Failed attempts reset for {count} account(s).')
    reset_failed_attempts.short_description = '↺ Reset failed attempts'
    
    def suspend_account(self, request, queryset):
        """Action to manually suspend accounts"""
        count = queryset.update(
            is_suspended=True,
            suspension_reason='Manually suspended by administrator'
        )
        logger.warning(f"Administrator {request.user.username} suspended {count} account(s)")
        self.message_user(request, f'{count} account(s) suspended.')
    suspend_account.short_description = '🔒 Suspend selected accounts'


@admin.register(LoginAttempt)
class LoginAttemptAdmin(admin.ModelAdmin):
    """Admin interface for LoginAttempt logging"""
    
    list_display = [
        'username',
        'status_badge',
        'ip_address',
        'timestamp',
        'user_link'
    ]
    
    list_filter = [
        'status',
        'timestamp',
        ('user', admin.RelatedOnlyFieldListFilter),
    ]
    
    search_fields = ['username', 'ip_address', 'user__username', 'error_message']
    
    fieldsets = (
        ('Login Attempt Information', {
            'fields': ('username', 'user', 'status', 'error_message')
        }),
        ('Client Information', {
            'fields': ('ip_address', 'user_agent'),
            'classes': ('collapse',)
        }),
        ('Timestamp', {
            'fields': ('timestamp',),
            'classes': ('collapse',)
        })
    )
    
    readonly_fields = ['username', 'user', 'ip_address', 'user_agent', 'status', 'error_message', 'timestamp']
    date_hierarchy = 'timestamp'
    ordering = ['-timestamp']
    
    def has_add_permission(self, request):
        """Prevent manual creation of login attempt records"""
        return False
    
    def has_change_permission(self, request, obj=None):
        """Prevent editing login attempt records"""
        return False
    
    def has_delete_permission(self, request, obj=None):
        """Allow deletion of login attempt records"""
        return request.user.is_superuser
    
    def status_badge(self, obj):
        """Display status with color badge"""
        colors = {
            'success': 'green',
            'failed': 'red',
            'suspended': 'darkred',
            'ip_blocked': 'burgundy',
            'rate_limit': 'orange',
        }
        color = colors.get(obj.status, 'gray')
        return format_html(
            '<span style="background-color: {}; color: white; padding: 3px 8px; border-radius: 3px; font-weight: bold;">{}</span>',
            color,
            obj.get_status_display()
        )
    status_badge.short_description = 'Status'
    
    def user_link(self, obj):
        """Display user as clickable link if available"""
        if obj.user:
            url = reverse('admin:auth_user_change', args=[obj.user.id])
            return format_html('<a href="{}">{}</a>', url, obj.user.username)
        return '-'
    user_link.short_description = 'User'


@admin.register(IPWhitelist)
class IPWhitelistAdmin(admin.ModelAdmin):
    """Admin interface for IP Whitelist management"""
    
    list_display = ['user_link', 'ip_address', 'description', 'created_at']
    list_filter = ['created_at', ('user', admin.RelatedOnlyFieldListFilter)]
    search_fields = ['user__username', 'ip_address', 'description']
    
    fieldsets = (
        ('IP Whitelist Entry', {
            'fields': ('user', 'ip_address', 'description')
        }),
        ('Information', {
            'fields': ('created_at',),
            'classes': ('collapse',)
        })
    )
    
    readonly_fields = ['created_at']
    date_hierarchy = 'created_at'
    
    def user_link(self, obj):
        """Display user as clickable link"""
        url = reverse('admin:auth_user_change', args=[obj.user.id])
        return format_html('<a href="{}">{}</a>', url, obj.user.username)
    user_link.short_description = 'User'
