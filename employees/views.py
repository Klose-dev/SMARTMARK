from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q
from django.core.paginator import Paginator
from django.http import JsonResponse
from .models import Employee, Department
from .forms import EmployeeForm
import cv2
import numpy as np
from face_recognition_app.services.face_recognition_service import get_face_recognition_service
from face_recognition_app.models import FaceEncoding


@login_required
def employee_list(request):
    """List all employees with search and filter"""
    query = request.GET.get('q', '')
    department_id = request.GET.get('department', '')
    status = request.GET.get('status', '')
    
    employees = Employee.objects.select_related('department').all()
    
    if query:
        employees = employees.filter(
            Q(employee_id__icontains=query) |
            Q(first_name__icontains=query) |
            Q(last_name__icontains=query) |
            Q(email__icontains=query)
        )
    
    if department_id:
        employees = employees.filter(department_id=department_id)
    
    if status == 'active':
        employees = employees.filter(is_active=True)
    elif status == 'inactive':
        employees = employees.filter(is_active=False)
    
    paginator = Paginator(employees, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    departments = Department.objects.all()
    
    context = {
        'page_obj': page_obj,
        'departments': departments,
        'query': query,
        'selected_department': department_id,
        'selected_status': status,
    }
    
    return render(request, 'employees/employee_list.html', context)


@login_required
def employee_create(request):
    """Create new employee"""
    if request.method == 'POST':
        form = EmployeeForm(request.POST, request.FILES)
        if form.is_valid():
            employee = form.save()
            messages.success(request, f'Employee {employee.full_name} created successfully.')
            return redirect('employee_face_registration', pk=employee.pk)
    else:
        form = EmployeeForm()
    
    return render(request, 'employees/employee_form.html', {'form': form, 'title': 'Add Employee'})


@login_required
def employee_update(request, pk):
    """Update employee information"""
    employee = get_object_or_404(Employee, pk=pk)
    
    if request.method == 'POST':
        form = EmployeeForm(request.POST, request.FILES, instance=employee)
        if form.is_valid():
            employee = form.save()
            messages.success(request, f'Employee {employee.full_name} updated successfully.')
            return redirect('employee_detail', pk=employee.pk)
    else:
        form = EmployeeForm(instance=employee)
    
    return render(request, 'employees/employee_form.html', {
        'form': form,
        'title': 'Edit Employee',
        'employee': employee
    })


@login_required
def employee_detail(request, pk):
    """View employee details"""
    employee = get_object_or_404(Employee.objects.select_related('department'), pk=pk)
    face_encodings = employee.face_encodings.all()
    recent_attendance = employee.attendance_records.order_by('-date')[:10]
    
    context = {
        'employee': employee,
        'face_encodings': face_encodings,
        'recent_attendance': recent_attendance,
    }
    
    return render(request, 'employees/employee_detail.html', context)


@login_required
def employee_delete(request, pk):
    """Delete employee"""
    employee = get_object_or_404(Employee, pk=pk)
    
    if request.method == 'POST':
        name = employee.full_name
        employee.delete()
        messages.success(request, f'Employee {name} deleted successfully.')
        return redirect('employee_list')
    
    return render(request, 'employees/employee_confirm_delete.html', {'employee': employee})


@login_required
def employee_face_registration(request, pk):
    """Face registration page for employee"""
    employee = get_object_or_404(Employee, pk=pk)
    face_encodings = employee.face_encodings.all()
    
    context = {
        'employee': employee,
        'face_encodings': face_encodings,
        'min_images': 5,
        'max_images': 10,
    }
    
    return render(request, 'employees/face_registration.html', context)

@login_required
def employee_toggle_status(request, pk):
    """Toggle employee active status"""
    employee = get_object_or_404(Employee, pk=pk)
    employee.is_active = not employee.is_active
    employee.save()
    
    status = "activated" if employee.is_active else "deactivated"
    messages.success(request, f'Employee {employee.full_name} has been {status}.')
    
    return redirect('employee_detail', pk=pk)

