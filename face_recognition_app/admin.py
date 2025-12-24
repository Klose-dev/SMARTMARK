from django.contrib import admin
from .models import FaceEncoding


@admin.register(FaceEncoding)
class FaceEncodingAdmin(admin.ModelAdmin):
    list_display = ['employee', 'quality_score', 'is_primary', 'created_at']
    list_filter = ['is_primary', 'created_at']
    search_fields = ['employee__first_name', 'employee__last_name', 'employee__employee_id']
    date_hierarchy = 'created_at'
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('employee')

