from datetime import time
from .models import SystemSettings


def get_setting(key, default):
    """Get system setting value with fallback"""
    try:
        setting = SystemSettings.objects.get(setting_key=key)
        return setting.get_typed_value()
    except SystemSettings.DoesNotExist:
        return default


def get_check_in_start_time():
    """Get check-in start time"""
    return get_setting('check_in_start_time', time(7, 0))


def get_check_in_end_time():
    """Get check-in end time"""
    return get_setting('check_in_end_time', time(10, 0))


def get_check_out_start_time():
    """Get check-out start time"""
    return get_setting('check_out_start_time', time(16, 0))


def get_check_out_end_time():
    """Get check-out end time"""
    return get_setting('check_out_end_time', time(20, 0))


def initialize_default_settings():
    """Initialize default system settings"""
    defaults = [
        {'setting_key': 'check_in_start_time', 'setting_value': '07:00', 'data_type': 'time', 'description': 'Check-in window start time'},
        {'setting_key': 'check_in_end_time', 'setting_value': '10:00', 'data_type': 'time', 'description': 'Check-in window end time'},
        {'setting_key': 'check_out_start_time', 'setting_value': '16:00', 'data_type': 'time', 'description': 'Check-out window start time'},
        {'setting_key': 'check_out_end_time', 'setting_value': '20:00', 'data_type': 'time', 'description': 'Check-out window end time'},
        {'setting_key': 'min_checkin_checkout_gap', 'setting_value': '6', 'data_type': 'integer', 'description': 'Minimum hours between check-in and check-out'},
        {'setting_key': 'attendance_cycle_hours', 'setting_value': '24', 'data_type': 'integer', 'description': 'Hours before next attendance cycle'},
    ]
    
    for setting_data in defaults:
        SystemSettings.objects.get_or_create(
            setting_key=setting_data['setting_key'],
            defaults=setting_data
        )
