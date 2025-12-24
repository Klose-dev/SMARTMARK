from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('live/', views.live_attendance, name='live_attendance'),
    path('recognize/', views.recognize_face, name='recognize_face'),
    path('mark/', views.mark_attendance, name='mark_attendance'),
    path('records/', views.attendance_records, name='attendance_records'),
    path('settings/', views.settings_view, name='settings'),
    path('ajax/today-attendance/', views.get_today_attendance_ajax, name='today_attendance_ajax'),
    path('cctv/', views.cctv_management, name='cctv_management'),
    path('cctv//start/', views.cctv_start, name='cctv_start'),
    path('cctv//stop/', views.cctv_stop, name='cctv_stop'),
]