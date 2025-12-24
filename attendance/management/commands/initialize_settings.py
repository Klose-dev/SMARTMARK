from django.core.management.base import BaseCommand
from attendance.models import SystemSettings


class Command(BaseCommand):
    help = 'Initialize default system settings'
    
    def handle(self, *args, **options):
        settings = [
            {
                'setting_key': 'check_in_start_time',
                'setting_value': '07:00',
                'data_type': 'time',
                'description': 'Check-in window start time'
            },
            {
                'setting_key': 'check_in_end_time',
                'setting_value': '10:00',
                'data_type': 'time',
                'description': 'Check-in window end time'
            },
            {
                'setting_key': 'check_out_start_time',
                'setting_value': '16:00',
                'data_type': 'time',
                'description': 'Check-out window start time'
            },
            {
                'setting_key': 'check_out_end_time',
                'setting_value': '20:00',
                'data_type': 'time',
                'description': 'Check-out window end time'
            },
            {
                'setting_key': 'min_checkin_checkout_gap',
                'setting_value': '6',
                'data_type': 'integer',
                'description': 'Minimum hours between check-in and check-out'
            },
            {
                'setting_key': 'attendance_cycle_hours',
                'setting_value': '24',
                'data_type': 'integer',
                'description': 'Hours before next attendance cycle'
            },
            {
                'setting_key': 'face_recognition_threshold',
                'setting_value': '0.6',
                'data_type': 'float',
                'description': 'Face matching threshold'
            },
            {
                'setting_key': 'confidence_threshold',
                'setting_value': '0.7',
                'data_type': 'float',
                'description': 'Minimum confidence for attendance marking'
            },
        ]
        
        created_count = 0
        for setting_data in settings:
            obj, created = SystemSettings.objects.get_or_create(
                setting_key=setting_data['setting_key'],
                defaults=setting_data
            )
            if created:
                created_count += 1
                self.stdout.write(self.style.SUCCESS(f"Created: {setting_data['setting_key']}"))
        
        self.stdout.write(self.style.SUCCESS(f"\nInitialization complete! Created {created_count} settings."))
