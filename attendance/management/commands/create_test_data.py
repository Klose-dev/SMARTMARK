from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from employees.models import Employee, Department
from datetime import date


class Command(BaseCommand):
    help = 'Create test data for development'
    
    def handle(self, *args, **options):
        # Create superuser
        if not User.objects.filter(username='admin').exists():
            User.objects.create_superuser('admin', 'admin@example.com', 'admin123')
            self.stdout.write(self.style.SUCCESS("Created superuser: admin/admin123"))
        
        # Create departments
        departments = ['Engineering', 'Human Resources', 'Sales', 'Marketing', 'Finance']
        for dept_name in departments:
            Department.objects.get_or_create(
                name=dept_name,
                defaults={'description': f'{dept_name} Department'}
            )
        
        self.stdout.write(self.style.SUCCESS(f"Created {len(departments)} departments"))
        
        # Create sample employees
        engineering = Department.objects.get(name='Engineering')
        hr = Department.objects.get(name='Human Resources')
        
        employees_data = [
            {
                'employee_id': 'EMP001',
                'first_name': 'John',
                'last_name': 'Doe',
                'email': 'john.doe@company.com',
                'phone': '+237670000001',
                'department': engineering,
                'designation': 'Software Engineer'
            },
            {
                'employee_id': 'EMP002',
                'first_name': 'Jane',
                'last_name': 'Smith',
                'email': 'jane.smith@company.com',
                'phone': '+237670000002',
                'department': engineering,
                'designation': 'Senior Developer'
            },
            {
                'employee_id': 'EMP003',
                'first_name': 'Alice',
                'last_name': 'Johnson',
                'email': 'alice.johnson@company.com',
                'phone': '+237670000003',
                'department': hr,
                'designation': 'HR Manager'
            },
        ]
        
        created_count = 0
        for emp_data in employees_data:
            employee, created = Employee.objects.get_or_create(
                employee_id=emp_data['employee_id'],
                defaults=emp_data
            )
            if created:
                created_count += 1
                self.stdout.write(f"Created: {employee.full_name}")
        
        self.stdout.write(self.style.SUCCESS(f"\nCreated {created_count} employees"))

