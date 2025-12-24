from django.contrib import admin
from .models import Attendance, AttendanceLog, SystemSettings, AuditLog,CCTVCamera


@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):
    list_display = ['employee', 'date', 'check_in_time', 'check_out_time', 'working_hours_display', 'status', 'is_manual']
    list_filter = ['status', 'is_manual', 'date']
    search_fields = ['employee__first_name', 'employee__last_name', 'employee__employee_id']
    date_hierarchy = 'date'
    list_per_page = 50
    
    fieldsets = (
        ('Employee & Date', {
            'fields': ('employee', 'date')
        }),
        ('Time Information', {
            'fields': ('check_in_time', 'check_out_time', 'check_in_confidence', 'check_out_confidence')
        }),
        ('Status', {
            'fields': ('status', 'is_manual', 'notes')
        }),
    )
    
    def working_hours_display(self, obj):
        hours = obj.working_hours
        return f'{hours:.2f}h' if hours else '-'
    working_hours_display.short_description = 'Working Hours'
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('employee')


@admin.register(AttendanceLog)
class AttendanceLogAdmin(admin.ModelAdmin):
    list_display = ['employee', 'log_type', 'timestamp', 'confidence_display']
    list_filter = ['log_type', 'timestamp']
    search_fields = ['employee__first_name', 'employee__last_name', 'employee__employee_id']
    date_hierarchy = 'timestamp'
    list_per_page = 100
    
    def confidence_display(self, obj):
        return f'{obj.confidence_score:.2%}'
    confidence_display.short_description = 'Confidence'
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('employee')


@admin.register(SystemSettings)
class SystemSettingsAdmin(admin.ModelAdmin):
    list_display = ['setting_key', 'setting_value', 'data_type', 'updated_at']
    list_filter = ['data_type']
    search_fields = ['setting_key', 'description']


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ['user', 'action', 'table_name', 'timestamp', 'ip_address']
    list_filter = ['action', 'timestamp']
    search_fields = ['user__username', 'table_name']
    date_hierarchy = 'timestamp'
    list_per_page = 100
    
    def has_add_permission(self, request):
        return False
    
    def has_change_permission(self, request, obj=None):
        return False

admin.register(CCTVCamera)
class CCTVCameraAdmin(admin.ModelAdmin):
    list_display = ['name', 'camera_type', 'location', 'is_active', 'created_at']
    list_filter = ['camera_type', 'is_active']
    search_fields = ['name', 'location']