from django.urls import path
from . import views

urlpatterns = [
    path('', views.reports_dashboard, name='reports_dashboard'),
    path('daily/', views.daily_attendance_report, name='daily_report'),
    path('monthly/', views.monthly_attendance_report, name='monthly_report'),
    path('employee/', views.employee_attendance_report, name='employee_report'),
    path('department/', views.department_attendance_report, name='department_report'),
    
    # Excel exports (already provided in previous artifact)
    path('export/daily/', views.export_daily_report_excel, name='export_daily_excel'),
    path('export/monthly/', views.export_monthly_report_excel, name='export_monthly_excel'),
    path('export/employee/', views.export_employee_report_excel, name='export_employee_excel'),
]