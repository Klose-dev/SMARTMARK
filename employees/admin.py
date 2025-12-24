from django.contrib import admin
from .models import Employee, Department


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ['name', 'employee_count', 'created_at']
    search_fields = ['name']
    
    def employee_count(self, obj):
        return obj.employees.count()
    employee_count.short_description = 'Employees'


@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = ['employee_id', 'full_name', 'email', 'department', 'designation', 'is_active', 'face_count']
    list_filter = ['is_active', 'department', 'date_joined']
    search_fields = ['employee_id', 'first_name', 'last_name', 'email']
    list_per_page = 25
    date_hierarchy = 'date_joined'
    
    fieldsets = (
        ('Personal Information', {
            'fields': ('employee_id', 'first_name', 'last_name', 'email', 'phone', 'profile_image')
        }),
        ('Professional Information', {
            'fields': ('department', 'designation')
        }),
        ('Account Status', {
            'fields': ('is_active',)
        }),
    )
    
    def face_count(self, obj):
        count = obj.face_encodings.count()
        if count >= 5:
            return f'✅ {count}'
        elif count > 0:
            return f'⚠️ {count}'
        else:
            return '❌ 0'
    face_count.short_description = 'Face Images'
