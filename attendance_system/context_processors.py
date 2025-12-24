from attendance.models import SystemSettings


def system_settings(request):
    """Make system settings available in all templates"""
    settings_dict = {}
    for setting in SystemSettings.objects.all():
        settings_dict[setting.setting_key] = setting.get_typed_value()
    
    return {'system_settings': settings_dict}

