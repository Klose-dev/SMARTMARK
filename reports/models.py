from django.db import models
from django.contrib.auth.models import User


class SavedReport(models.Model):
    """Saved report templates"""
    
    REPORT_TYPE_CHOICES = [
        ('daily', 'Daily Attendance'),
        ('monthly', 'Monthly Summary'),
        ('employee', 'Employee History'),
        ('department', 'Department Report'),
        ('late', 'Late Arrivals'),
        ('absent', 'Absenteeism'),
        ('custom', 'Custom Report'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='saved_reports')
    name = models.CharField(max_length=200)
    report_type = models.CharField(max_length=20, choices=REPORT_TYPE_CHOICES)
    
    filters = models.JSONField(default=dict, help_text="Report filter parameters")
    columns = models.JSONField(default=list, help_text="Selected columns")
    
    is_scheduled = models.BooleanField(default=False)
    schedule_frequency = models.CharField(max_length=20, null=True, blank=True, choices=[
        ('daily', 'Daily'),
        ('weekly', 'Weekly'),
        ('monthly', 'Monthly'),
    ])
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.name} - {self.report_type}"
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Saved Report'
        verbose_name_plural = 'Saved Reports'
