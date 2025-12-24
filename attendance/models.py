from django.db import models
from django.utils import timezone
from datetime import datetime, time, timedelta
from employees.models import Employee
from django.contrib.auth.models import User

class Attendance(models.Model):
    """Daily attendance record for employees"""
    
    STATUS_CHOICES = [
        ('present', 'Present'),
        ('absent', 'Absent'),
        ('late', 'Late'),
        ('half_day', 'Half Day'),
        ('on_leave', 'On Leave'),
    ]
    
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name='attendance_records')
    date = models.DateField(default=timezone.now)
    
    check_in_time = models.TimeField(null=True, blank=True)
    check_out_time = models.TimeField(null=True, blank=True)
    
    check_in_confidence = models.FloatField(null=True, blank=True)
    check_out_confidence = models.FloatField(null=True, blank=True)
    
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='absent')
    
    notes = models.TextField(blank=True)
    is_manual = models.BooleanField(default=False, help_text="Manually marked attendance")
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.employee.full_name} - {self.date} - {self.status}"
    
    def calculate_working_hours(self):
        """Calculate total working hours"""
        if self.check_in_time and self.check_out_time:
            check_in_dt = datetime.combine(self.date, self.check_in_time)
            check_out_dt = datetime.combine(self.date, self.check_out_time)
            delta = check_out_dt - check_in_dt
            return delta.total_seconds() / 3600  # Return hours
        return 0.0
    
    @property
    def working_hours(self):
        return self.calculate_working_hours()
    
    def is_late_arrival(self):
        """Check if employee arrived late"""
        from .utils import get_check_in_end_time
        check_in_end = get_check_in_end_time()
        
        if self.check_in_time and check_in_end:
            return self.check_in_time > check_in_end
        return False
    
    def is_early_departure(self):
        """Check if employee left early"""
        from .utils import get_check_out_start_time
        check_out_start = get_check_out_start_time()
        
        if self.check_out_time and check_out_start:
            return self.check_out_time < check_out_start
        return False
    
    class Meta:
        ordering = ['-date', 'employee']
        unique_together = ['employee', 'date']
        verbose_name = 'Attendance'
        verbose_name_plural = 'Attendance Records'
        indexes = [
            models.Index(fields=['date', 'employee']),
            models.Index(fields=['status']),
        ]


class AttendanceLog(models.Model):
    """Detailed log of each attendance marking event"""
    
    LOG_TYPE_CHOICES = [
        ('check_in', 'Check In'),
        ('check_out', 'Check Out'),
    ]
    
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name='attendance_logs')
    timestamp = models.DateTimeField(default=timezone.now)
    log_type = models.CharField(max_length=20, choices=LOG_TYPE_CHOICES)
    confidence_score = models.FloatField()
    
    image_path = models.ImageField(upload_to='attendance_logs/%Y/%m/%d/', null=True, blank=True)
    
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.employee.full_name} - {self.log_type} - {self.timestamp}"
    
    class Meta:
        ordering = ['-timestamp']
        verbose_name = 'Attendance Log'
        verbose_name_plural = 'Attendance Logs'
        indexes = [
            models.Index(fields=['-timestamp']),
            models.Index(fields=['employee', '-timestamp']),
        ]


class SystemSettings(models.Model):
    """System-wide configuration settings"""
    setting_key = models.CharField(max_length=100, unique=True)
    setting_value = models.TextField()
    description = models.TextField(blank=True)
    data_type = models.CharField(max_length=20, default='string', choices=[
        ('string', 'String'),
        ('integer', 'Integer'),
        ('float', 'Float'),
        ('boolean', 'Boolean'),
        ('time', 'Time'),
    ])
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.setting_key}: {self.setting_value}"
    
    def get_typed_value(self):
        """Return value with appropriate type"""
        if self.data_type == 'integer':
            return int(self.setting_value)
        elif self.data_type == 'float':
            return float(self.setting_value)
        elif self.data_type == 'boolean':
            return self.setting_value.lower() in ['true', '1', 'yes']
        elif self.data_type == 'time':
            return datetime.strptime(self.setting_value, '%H:%M').time()
        return self.setting_value
    
    class Meta:
        verbose_name = 'System Setting'
        verbose_name_plural = 'System Settings'
        ordering = ['setting_key']


class AuditLog(models.Model):
    """Audit trail for admin actions"""
    
    ACTION_CHOICES = [
        ('create', 'Create'),
        ('update', 'Update'),
        ('delete', 'Delete'),
        ('login', 'Login'),
        ('logout', 'Logout'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='audit_logs')
    action = models.CharField(max_length=20, choices=ACTION_CHOICES)
    
    table_name = models.CharField(max_length=50)
    record_id = models.IntegerField(null=True, blank=True)
    
    old_value = models.TextField(blank=True)
    new_value = models.TextField(blank=True)
    
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    
    timestamp = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.user} - {self.action} - {self.table_name} - {self.timestamp}"
    
    class Meta:
        ordering = ['-timestamp']
        verbose_name = 'Audit Log'
        verbose_name_plural = 'Audit Logs'
        indexes = [
            models.Index(fields=['-timestamp']),
            models.Index(fields=['user', '-timestamp']),
        ]



class CCTVCamera(models.Model):
    """CCTV Camera configuration"""
    
    CAMERA_TYPES = [
        ('rtsp', 'RTSP Stream'),
        ('http', 'HTTP/MJPEG Stream'),
        ('usb', 'USB Camera'),
        ('ip', 'IP Camera'),
    ]
    
    name = models.CharField(max_length=100)
    camera_type = models.CharField(max_length=20, choices=CAMERA_TYPES)
    camera_url = models.CharField(max_length=500, help_text="Camera stream URL or device index")
    
    # Optional authentication
    username = models.CharField(max_length=100, blank=True)
    password = models.CharField(max_length=100, blank=True)
    
    # Location info
    location = models.CharField(max_length=200, blank=True)
    description = models.TextField(blank=True)
    
    # Settings
    is_active = models.BooleanField(default=True)
    recognition_interval = models.IntegerField(default=300, help_text="Seconds between recognitions for same person")
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.name} ({self.get_camera_type_display()})"
    
    def get_full_url(self):
        """Build full camera URL with authentication if needed"""
        if self.camera_type == 'rtsp' and self.username and self.password:
            # Extract protocol and rest of URL
            if '://' in self.camera_url:
                protocol, rest = self.camera_url.split('://', 1)
                return f"{protocol}://{self.username}:{self.password}@{rest}"
        return self.camera_url
    
    class Meta:
        verbose_name = 'CCTV Camera'
        verbose_name_plural = 'CCTV Cameras'
