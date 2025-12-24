# attendance/management/commands/verify_attendance.py
# This command helps debug and verify attendance records

from django.core.management.base import BaseCommand
from django.utils import timezone
from attendance.models import Attendance, AttendanceLog
from employees.models import Employee


class Command(BaseCommand):
    help = 'Verify and display attendance records for debugging'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--date',
            type=str,
            help='Date in YYYY-MM-DD format (default: today)',
        )
        parser.add_argument(
            '--employee',
            type=str,
            help='Employee ID to check specific employee',
        )
        parser.add_argument(
            '--fix',
            action='store_true',
            help='Attempt to fix missing attendance records from logs',
        )
    
    def handle(self, *args, **options):
        from datetime import datetime
        
        # Get target date
        if options['date']:
            target_date = datetime.strptime(options['date'], '%Y-%m-%d').date()
        else:
            target_date = timezone.now().date()
        
        self.stdout.write(f"\n{'='*60}")
        self.stdout.write(self.style.SUCCESS(f"Attendance Verification for {target_date}"))
        self.stdout.write(f"{'='*60}\n")
        
        # Check attendance records
        if options['employee']:
            attendance_records = Attendance.objects.filter(
                date=target_date,
                employee__employee_id=options['employee']
            ).select_related('employee')
        else:
            attendance_records = Attendance.objects.filter(
                date=target_date
            ).select_related('employee')
        
        self.stdout.write(f"Found {attendance_records.count()} attendance records\n")
        
        if attendance_records.exists():
            self.stdout.write(self.style.SUCCESS("Attendance Records:"))
            self.stdout.write("-" * 100)
            self.stdout.write(f"{'ID':<5} {'Employee':<25} {'Check-In':<12} {'Check-Out':<12} {'Status':<10} {'Hours':<8}")
            self.stdout.write("-" * 100)
            
            for record in attendance_records:
                check_in = record.check_in_time.strftime('%H:%M:%S') if record.check_in_time else 'Not marked'
                check_out = record.check_out_time.strftime('%H:%M:%S') if record.check_out_time else 'Not marked'
                hours = f"{record.working_hours:.2f}h" if record.working_hours else '0.00h'
                
                self.stdout.write(
                    f"{record.id:<5} "
                    f"{record.employee.full_name:<25} "
                    f"{check_in:<12} "
                    f"{check_out:<12} "
                    f"{record.status:<10} "
                    f"{hours:<8}"
                )
        else:
            self.stdout.write(self.style.WARNING("No attendance records found"))
        
        # Check attendance logs
        self.stdout.write("\n")
        if options['employee']:
            logs = AttendanceLog.objects.filter(
                timestamp__date=target_date,
                employee__employee_id=options['employee']
            ).select_related('employee').order_by('timestamp')
        else:
            logs = AttendanceLog.objects.filter(
                timestamp__date=target_date
            ).select_related('employee').order_by('timestamp')
        
        self.stdout.write(f"Found {logs.count()} attendance log entries\n")
        
        if logs.exists():
            self.stdout.write(self.style.SUCCESS("Attendance Logs:"))
            self.stdout.write("-" * 100)
            self.stdout.write(f"{'ID':<5} {'Employee':<25} {'Type':<12} {'Time':<12} {'Confidence':<12}")
            self.stdout.write("-" * 100)
            
            for log in logs:
                self.stdout.write(
                    f"{log.id:<5} "
                    f"{log.employee.full_name:<25} "
                    f"{log.log_type:<12} "
                    f"{log.timestamp.strftime('%H:%M:%S'):<12} "
                    f"{log.confidence_score:.2%}"
                )
        else:
            self.stdout.write(self.style.WARNING("No attendance logs found"))
        
        # Fix option
        if options['fix']:
            self.stdout.write("\n")
            self.stdout.write(self.style.WARNING("Attempting to fix missing attendance records..."))
            
            fixed_count = 0
            for log in logs:
                # Check if attendance record exists
                attendance, created = Attendance.objects.get_or_create(
                    employee=log.employee,
                    date=target_date,
                    defaults={'status': 'present'}
                )
                
                if log.log_type == 'check_in' and not attendance.check_in_time:
                    attendance.check_in_time = log.timestamp.time()
                    attendance.check_in_confidence = log.confidence_score
                    attendance.status = 'present'
                    attendance.save()
                    fixed_count += 1
                    self.stdout.write(f"  ✓ Fixed check-in for {log.employee.full_name}")
                
                elif log.log_type == 'check_out' and not attendance.check_out_time:
                    attendance.check_out_time = log.timestamp.time()
                    attendance.check_out_confidence = log.confidence_score
                    attendance.save()
                    fixed_count += 1
                    self.stdout.write(f"  ✓ Fixed check-out for {log.employee.full_name}")
            
            self.stdout.write(self.style.SUCCESS(f"\nFixed {fixed_count} attendance records"))
        
        # Summary
        self.stdout.write("\n" + "="*60)
        self.stdout.write(self.style.SUCCESS("Summary:"))
        
        total_employees = Employee.objects.filter(is_active=True).count()
        present = attendance_records.filter(status__in=['present', 'late']).count()
        absent = total_employees - present
        
        self.stdout.write(f"Total Active Employees: {total_employees}")
        self.stdout.write(f"Present: {present}")
        self.stdout.write(f"Absent: {absent}")
        self.stdout.write(f"Attendance Rate: {(present/total_employees*100):.1f}%" if total_employees > 0 else "N/A")
        self.stdout.write("="*60 + "\n")