from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.db.models import Count, Q, Avg, Sum
from django.utils import timezone
from datetime import datetime, timedelta
from attendance.models import Attendance, AttendanceLog
from employees.models import Employee, Department
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.chart import BarChart, PieChart, Reference
import pandas as pd
from io import BytesIO
from django.utils.dateparse import parse_date

@login_required
def reports_dashboard(request):
    """Reports dashboard with available report types"""
    context = {
        'page_title': 'Reports Dashboard'
    }
    return render(request, 'reports/dashboard.html', context)


@login_required
def daily_attendance_report(request):
    """Generate daily attendance report - COMPLETE VERSION"""
    # Get date from query params or use today
    date_str = request.GET.get('date')
    if date_str:
        try:
            selected_date = datetime.strptime(date_str, '%Y-%m-%d').date()
        except ValueError:
            selected_date = timezone.now().date()
    else:
        selected_date = timezone.now().date()
    
    # Get all active employees
    employees = Employee.objects.filter(is_active=True).select_related('department')
    
    # Get attendance for the date
    attendance_records = Attendance.objects.filter(date=selected_date).select_related('employee')
    attendance_dict = {a.employee.id: a for a in attendance_records}
    
    report_data = []
    for employee in employees:
        attendance = attendance_dict.get(employee.id)
        
        if attendance:
            status = attendance.get_status_display()
            check_in = attendance.check_in_time.strftime('%H:%M:%S') if attendance.check_in_time else '-'
            check_out = attendance.check_out_time.strftime('%H:%M:%S') if attendance.check_out_time else '-'
            hours = attendance.working_hours if attendance.working_hours else 0
        else:
            status = 'Absent'
            check_in = '-'
            check_out = '-'
            hours = 0
        
        report_data.append({
            'employee': employee,
            'attendance': attendance,
            'status': status,
            'check_in': check_in,
            'check_out': check_out,
            'hours': hours,
        })
    
    # Statistics
    total = len(report_data)
    present = sum(1 for r in report_data if r['status'] in ['Present', 'Late'])
    absent = total - present
    late = sum(1 for r in report_data if r['status'] == 'Late')
    
    context = {
        'selected_date': selected_date,
        'report_data': report_data,
        'stats': {
            'total': total,
            'present': present,
            'absent': absent,
            'late': late,
            'attendance_rate': (present / total * 100) if total > 0 else 0
        }
    }
    
    return render(request, 'reports/daily_report.html', context)



@login_required
def monthly_attendance_report(request):
    """Generate monthly attendance summary - COMPLETE VERSION"""
    # Get month and year from query params or use current
    month = int(request.GET.get('month', timezone.now().month))
    year = int(request.GET.get('year', timezone.now().year))
    
    # Get date range
    from calendar import monthrange
    _, last_day = monthrange(year, month)
    start_date = datetime(year, month, 1).date()
    end_date = datetime(year, month, last_day).date()
    
    # Get all active employees
    employees = Employee.objects.filter(is_active=True).select_related('department')
    
    # Get attendance records for the month
    attendance_records = Attendance.objects.filter(
        date__gte=start_date,
        date__lte=end_date
    ).select_related('employee')
    
    # Organize data by employee
    report_data = []
    for employee in employees:
        emp_attendance = attendance_records.filter(employee=employee)
        
        total_days = (end_date - start_date).days + 1
        present_days = emp_attendance.filter(status__in=['present', 'late']).count()
        absent_days = total_days - present_days
        late_days = emp_attendance.filter(status='late').count()
        
        total_hours = sum([a.working_hours for a in emp_attendance if a.working_hours])
        
        report_data.append({
            'employee': employee,
            'total_days': total_days,
            'present_days': present_days,
            'absent_days': absent_days,
            'late_days': late_days,
            'total_hours': total_hours,
            'attendance_rate': (present_days / total_days * 100) if total_days > 0 else 0
        })
    
    context = {
        'month': month,
        'year': year,
        'month_name': datetime(year, month, 1).strftime('%B'),
        'report_data': report_data,
        'start_date': start_date,
        'end_date': end_date,
    }
    
    return render(request, 'reports/monthly_report.html', context)


@login_required
def employee_attendance_report(request):
    """Generate individual employee attendance report - COMPLETE VERSION"""
    employee_id = request.GET.get('employee')
    start_date_str = request.GET.get('start_date')
    end_date_str = request.GET.get('end_date')
    
    # If no employee selected, show selection page
    if not employee_id:
        employees = Employee.objects.filter(is_active=True)
        return render(request, 'reports/employee_select.html', {'employees': employees})
    
    employee = Employee.objects.get(pk=employee_id)
    
    # Date range
    if start_date_str and end_date_str:
        start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
        end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
    else:
        end_date = timezone.now().date()
        start_date = end_date - timedelta(days=30)
    
    # Get attendance records
    attendance_records = Attendance.objects.filter(
        employee=employee,
        date__gte=start_date,
        date__lte=end_date
    ).order_by('-date')
    
    # Calculate statistics
    total_days = (end_date - start_date).days + 1
    present_days = attendance_records.filter(status__in=['present', 'late']).count()
    absent_days = total_days - present_days
    late_days = attendance_records.filter(status='late').count()
    total_hours = sum([a.working_hours for a in attendance_records if a.working_hours])
    
    context = {
        'employee': employee,
        'start_date': start_date,
        'end_date': end_date,
        'attendance_records': attendance_records,
        'stats': {
            'total_days': total_days,
            'present_days': present_days,
            'absent_days': absent_days,
            'late_days': late_days,
            'total_hours': total_hours,
            'attendance_rate': (present_days / total_days * 100) if total_days > 0 else 0,
            'average_hours': total_hours / present_days if present_days > 0 else 0
        }
    }
    
    return render(request, 'reports/employee_report.html', context)


@login_required
def department_attendance_report(request):
    """Generate department-wise attendance report - COMPLETE VERSION"""
    date_str = request.GET.get('date', timezone.now().date().isoformat())
    selected_date = datetime.strptime(date_str, '%Y-%m-%d').date()
    
    departments = Department.objects.all()
    
    report_data = []
    for dept in departments:
        employees = Employee.objects.filter(department=dept, is_active=True)
        total_employees = employees.count()
        
        if total_employees == 0:
            continue
        
        attendance = Attendance.objects.filter(
            employee__in=employees,
            date=selected_date
        )
        
        present = attendance.filter(status__in=['present', 'late']).count()
        absent = total_employees - present
        late = attendance.filter(status='late').count()
        
        report_data.append({
            'department': dept,
            'total_employees': total_employees,
            'present': present,
            'absent': absent,
            'late': late,
            'attendance_rate': (present / total_employees * 100) if total_employees > 0 else 0
        })
    
    context = {
        'selected_date': selected_date,
        'report_data': report_data,
    }
    
    return render(request, 'reports/department_report.html', context)


@login_required
def export_daily_report_excel(request):
    """Export daily attendance report to Excel"""
    date_str = request.GET.get('date')
    selected_date = selected_date = parse_date(date_str) or timezone.now().date()
    
    # Create workbook
    wb = Workbook()
    ws = wb.active
    ws.title = f"Attendance {selected_date}"
    
    # Styling
    header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF", size=12)
    border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )
    
    # Title
    ws.merge_cells('A1:H1')
    ws['A1'] = f'Daily Attendance Report - {selected_date.strftime("%B %d, %Y")}'
    ws['A1'].font = Font(bold=True, size=14)
    ws['A1'].alignment = Alignment(horizontal='center')
    
    # Headers
    headers = ['Employee ID', 'Name', 'Department', 'Check-In', 'Check-Out', 'Hours', 'Status', 'Notes']
    ws.append([])  # Empty row
    ws.append(headers)
    
    # Style headers
    for cell in ws[3]:
        cell.fill = header_fill
        cell.font = header_font
        cell.border = border
        cell.alignment = Alignment(horizontal='center', vertical='center')
    
    # Get data
    employees = Employee.objects.filter(is_active=True).select_related('department')
    attendance_records = Attendance.objects.filter(date=selected_date).select_related('employee')
    attendance_dict = {a.employee.id: a for a in attendance_records}
    
    # Data rows
    present_count = 0
    absent_count = 0
    late_count = 0
    
    for employee in employees:
        attendance = attendance_dict.get(employee.id)
        
        if attendance:
            status = attendance.get_status_display()
            check_in = attendance.check_in_time.strftime('%H:%M:%S') if attendance.check_in_time else '-'
            check_out = attendance.check_out_time.strftime('%H:%M:%S') if attendance.check_out_time else '-'
            hours = f"{attendance.working_hours:.2f}" if attendance.working_hours else '0.00'
            
            if attendance.status in ['present', 'late']:
                present_count += 1
            if attendance.status == 'late':
                late_count += 1
        else:
            status = 'Absent'
            check_in = '-'
            check_out = '-'
            hours = '0.00'
            absent_count += 1
        
        row = [
            employee.employee_id,
            employee.full_name,
            employee.department.name if employee.department else '-',
            check_in,
            check_out,
            hours,
            status,
            ''
        ]
        ws.append(row)
        
        # Apply borders
        for cell in ws[ws.max_row]:
            cell.border = border
            if cell.column == 6:  # Hours column
                cell.alignment = Alignment(horizontal='right')
            elif cell.column == 7:  # Status column
                cell.alignment = Alignment(horizontal='center')
                # Color code status
                if status == 'Present':
                    cell.fill = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")
                elif status == 'Absent':
                    cell.fill = PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid")
                elif status == 'Late':
                    cell.fill = PatternFill(start_color="FFEB9C", end_color="FFEB9C", fill_type="solid")
    
    # Summary section
    ws.append([])
    ws.append(['Summary'])
    ws[ws.max_row][0].font = Font(bold=True, size=12)
    
    total_employees = len(employees)
    summary_data = [
        ['Total Employees:', total_employees],
        ['Present:', present_count],
        ['Absent:', absent_count],
        ['Late:', late_count],
        ['Attendance Rate:', f"{(present_count/total_employees*100):.2f}%" if total_employees > 0 else '0%']
    ]
    
    for item in summary_data:
        ws.append(item)
        ws[ws.max_row][0].font = Font(bold=True)
    
    # Adjust column widths
    ws.column_dimensions['A'].width = 15
    ws.column_dimensions['B'].width = 25
    ws.column_dimensions['C'].width = 20
    ws.column_dimensions['D'].width = 12
    ws.column_dimensions['E'].width = 12
    ws.column_dimensions['F'].width = 10
    ws.column_dimensions['G'].width = 15
    ws.column_dimensions['H'].width = 30
    
    # Save to response
    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = f'attachment; filename=attendance_{selected_date}.xlsx'
    
    wb.save(response)
    return response


@login_required
def export_monthly_report_excel(request):
    """Export monthly attendance report to Excel"""
    month = int(request.GET.get('month', timezone.now().month))
    year = int(request.GET.get('year', timezone.now().year))
    
    from calendar import monthrange
    _, last_day = monthrange(year, month)
    start_date = datetime(year, month, 1).date()
    end_date = datetime(year, month, last_day).date()
    
    # Create workbook
    wb = Workbook()
    ws = wb.active
    ws.title = f"{datetime(year, month, 1).strftime('%B %Y')}"
    
    # Styling
    header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF", size=12)
    border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )
    
    # Title
    ws.merge_cells('A1:I1')
    ws['A1'] = f'Monthly Attendance Summary - {datetime(year, month, 1).strftime("%B %Y")}'
    ws['A1'].font = Font(bold=True, size=14)
    ws['A1'].alignment = Alignment(horizontal='center')
    
    # Headers
    headers = ['Employee ID', 'Name', 'Department', 'Total Days', 'Present', 'Absent', 'Late', 'Total Hours', 'Attendance %']
    ws.append([])
    ws.append(headers)
    
    # Style headers
    for cell in ws[3]:
        cell.fill = header_fill
        cell.font = header_font
        cell.border = border
        cell.alignment = Alignment(horizontal='center', vertical='center')
    
    # Get data
    employees = Employee.objects.filter(is_active=True).select_related('department')
    attendance_records = Attendance.objects.filter(
        date__gte=start_date,
        date__lte=end_date
    ).select_related('employee')
    
    total_days = (end_date - start_date).days + 1
    
    for employee in employees:
        emp_attendance = attendance_records.filter(employee=employee)
        
        present_days = emp_attendance.filter(status__in=['present', 'late']).count()
        absent_days = total_days - present_days
        late_days = emp_attendance.filter(status='late').count()
        total_hours = sum([a.working_hours for a in emp_attendance if a.working_hours])
        attendance_rate = (present_days / total_days * 100) if total_days > 0 else 0
        
        row = [
            employee.employee_id,
            employee.full_name,
            employee.department.name if employee.department else '-',
            total_days,
            present_days,
            absent_days,
            late_days,
            f"{total_hours:.2f}",
            f"{attendance_rate:.2f}%"
        ]
        ws.append(row)
        
        # Apply borders and alignment
        for cell in ws[ws.max_row]:
            cell.border = border
            if cell.column >= 4:  # Number columns
                cell.alignment = Alignment(horizontal='right')
    
    # Adjust column widths
    ws.column_dimensions['A'].width = 15
    ws.column_dimensions['B'].width = 25
    ws.column_dimensions['C'].width = 20
    ws.column_dimensions['D'].width = 12
    ws.column_dimensions['E'].width = 12
    ws.column_dimensions['F'].width = 12
    ws.column_dimensions['G'].width = 12
    ws.column_dimensions['H'].width = 15
    ws.column_dimensions['I'].width = 15
    
    # Save to response
    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = f'attachment; filename=monthly_attendance_{year}_{month:02d}.xlsx'
    
    wb.save(response)
    return response


@login_required
def export_employee_report_excel(request):
    """Export individual employee report to Excel"""
    employee_id = request.GET.get('employee')
    start_date_str = request.GET.get('start_date')
    end_date_str = request.GET.get('end_date')
    
    employee = Employee.objects.get(pk=employee_id)
    start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
    end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
    
    # Create workbook
    wb = Workbook()
    ws = wb.active
    ws.title = f"{employee.employee_id}"
    
    # Title
    ws.merge_cells('A1:F1')
    ws['A1'] = f'Attendance Report - {employee.full_name}'
    ws['A1'].font = Font(bold=True, size=14)
    ws['A1'].alignment = Alignment(horizontal='center')
    
    ws.append([])
    ws.append([f'Period: {start_date} to {end_date}'])
    ws.append([f'Department: {employee.department.name if employee.department else "N/A"}'])
    
    # Headers
    headers = ['Date', 'Day', 'Check-In', 'Check-Out', 'Hours', 'Status']
    ws.append([])
    ws.append(headers)
    
    # Get attendance records
    attendance_records = Attendance.objects.filter(
        employee=employee,
        date__gte=start_date,
        date__lte=end_date
    ).order_by('date')
    
    for attendance in attendance_records:
        row = [
            attendance.date.strftime('%Y-%m-%d'),
            attendance.date.strftime('%A'),
            attendance.check_in_time.strftime('%H:%M:%S') if attendance.check_in_time else '-',
            attendance.check_out_time.strftime('%H:%M:%S') if attendance.check_out_time else '-',
            f"{attendance.working_hours:.2f}" if attendance.working_hours else '0.00',
            attendance.get_status_display()
        ]
        ws.append(row)
    
    # Adjust column widths
    for col in ['A', 'B', 'C', 'D', 'E', 'F']:
        ws.column_dimensions[col].width = 15
    
    # Save to response
    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = f'attachment; filename={employee.employee_id}_attendance.xlsx'
    
    wb.save(response)
    return response
