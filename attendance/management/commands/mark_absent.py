from django.core.management.base import BaseCommand
from django.utils import timezone
from attendance.models import Attendance
from employees.models import Employee


class Command(BaseCommand):
    help = 'Mark absent for employees who did not check in'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--date',
            type=str,
            help='Date in YYYY-MM-DD format (default: today)',
        )
    
    def handle(self, *args, **options):
        if options['date']:
            from datetime import datetime
            target_date = datetime.strptime(options['date'], '%Y-%m-%d').date()
        else:
            target_date = timezone.now().date()
        
        active_employees = Employee.objects.filter(is_active=True)
        marked_count = 0
        
        for employee in active_employees:
            attendance, created = Attendance.objects.get_or_create(
                employee=employee,
                date=target_date,
                defaults={'status': 'absent'}
            )
            
            if created:
                marked_count += 1
                self.stdout.write(f"Marked absent: {employee.full_name}")
        
        self.stdout.write(self.style.SUCCESS(f"\nMarked {marked_count} employees as absent for {target_date}"))

