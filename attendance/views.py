# attendance/views.py - COMPLETE FILE WITH ALL FUNCTIONS

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.db.models import Q, Count
from django.utils import timezone
from django.contrib import messages
from datetime import datetime, timedelta, time as time_class  # Renamed import
from .models import Attendance, AttendanceLog, SystemSettings, CCTVCamera
from employees.models import Employee, Department
from face_recognition_app.models import FaceEncoding
from face_recognition_app.services.face_recognition_service import get_face_recognition_service
from face_recognition_app.services.cctv_service import *
import cv2
import json
import numpy as np
import base64


# ==================== UTILITY FUNCTIONS ====================

def get_setting(key, default):
    """Get system setting value with fallback"""
    try:
        setting = SystemSettings.objects.get(setting_key=key)
        return setting.get_typed_value()
    except SystemSettings.DoesNotExist:
        return default


def get_all_face_encodings():
    """Load all face encodings from database"""
    face_service = get_face_recognition_service()
    encodings_dict = {}
    
    face_encodings = FaceEncoding.objects.select_related('employee').filter(employee__is_active=True)
    
    for face_encoding in face_encodings:
        employee_id = str(face_encoding.employee.pk)
        encoding = face_service.deserialize_encoding(face_encoding.encoding_data)
        
        if employee_id not in encodings_dict:
            encodings_dict[employee_id] = []
        
        encodings_dict[employee_id].append(encoding)
    
    return encodings_dict


def can_mark_attendance(employee_obj):  # Renamed parameter from 'employee' to 'employee_obj'
    """Check if employee can mark attendance now"""
    now = timezone.now()
    today = now.date()
    current_time = now.time()
    
    # Get attendance settings - using time_class from datetime
    check_in_start = get_setting('check_in_start_time', time_class(7, 0))  # Fixed: time_class instead of time
    check_in_end = get_setting('check_in_end_time', time_class(10, 0))     # Fixed: time_class instead of time
    check_out_start = get_setting('check_out_start_time', time_class(16, 0))  # Fixed: time_class instead of time
    check_out_end = get_setting('check_out_end_time', time_class(20, 0))     # Fixed: time_class instead of time
    
    # Check existing attendance for today
    try:
        attendance = Attendance.objects.get(employee=employee_obj, date=today)
        
        # Check if already checked out
        if attendance.check_out_time:
            return False, 'Already checked out for today. Attendance cycle complete.'
        
        # Check if can check out
        if attendance.check_in_time:
            # Calculate time difference since check-in
            check_in_datetime = datetime.combine(today, attendance.check_in_time)
            check_in_aware = timezone.make_aware(check_in_datetime) if timezone.is_naive(check_in_datetime) else check_in_datetime
            time_diff = (now - check_in_aware).total_seconds() / 3600
            
            min_gap = get_setting('min_checkin_checkout_gap', 6)
            
            if time_diff < min_gap:
                hours_remaining = min_gap - time_diff
                return False, f'Please wait {hours_remaining:.1f} more hours before check-out (minimum {min_gap} hours gap required)'
            
            # Check if within check-out window
            if check_out_start <= current_time <= check_out_end:
                return True, 'Ready for check-out'
            else:
                return False, f'Check-out allowed between {check_out_start.strftime("%H:%M")} and {check_out_end.strftime("%H:%M")}'
    
    except Attendance.DoesNotExist:
        # No attendance record exists - check if can check in
        if check_in_start <= current_time <= check_in_end:
            return True, 'Ready for check-in'
        else:
            return False, f'Check-in allowed between {check_in_start.strftime("%H:%M")} and {check_in_end.strftime("%H:%M")}'
    
    return False, 'Cannot mark attendance at this time'


def auto_mark_attendance(employee_pk, confidence, image):
    """
    Automatically mark attendance without user interaction
    
    Args:
        employee_pk: Employee primary key
        confidence: Recognition confidence score
        image: Captured image (numpy array)
    
    Returns:
        dict: Result of attendance marking
    """
    try:
        employee = Employee.objects.get(pk=employee_pk)
        
        # Check if can mark
        can_mark, message = can_mark_attendance(employee)
        if not can_mark:
            return {'success': False, 'message': message}
        
        now = timezone.now()
        today = now.date()
        current_time = now.time()
        
        # Get or create attendance record
        attendance, created = Attendance.objects.get_or_create(
            employee=employee,
            date=today,
            defaults={'status': 'present'}
        )
        
        # Determine if check-in or check-out
        if not attendance.check_in_time:
            # Check-in
            attendance.check_in_time = current_time
            attendance.check_in_confidence = confidence
            
            # Check if late
            check_in_end = get_setting('check_in_end_time', time_class(10, 0))  # Fixed: time_class instead of time
            if current_time > check_in_end:
                attendance.status = 'late'
            else:
                attendance.status = 'present'
            
            log_type = 'check_in'
            attendance.save()
            
        elif not attendance.check_out_time:
            # Check-out
            attendance.check_out_time = current_time
            attendance.check_out_confidence = confidence
            attendance.save()
            
            log_type = 'check_out'
        else:
            return {'success': False, 'message': 'Already marked for today'}
        
        # Create attendance log
        AttendanceLog.objects.create(
            employee=employee,
            timestamp=now,
            log_type=log_type,
            confidence_score=confidence
        )
        
        return {
            'success': True,
            'message': f'{log_type.replace("_", " ").title()} marked automatically',
            'log_type': log_type,
            'time': current_time.strftime('%H:%M:%S')
        }
        
    except Exception as e:
        return {'success': False, 'message': str(e)}


# ==================== VIEW FUNCTIONS ====================

@login_required
def dashboard(request):
    """Main dashboard view"""
    today = timezone.now().date()
    
    # Statistics
    total_employees = Employee.objects.filter(is_active=True).count()
    present_today = Attendance.objects.filter(
        date=today, 
        status__in=['present', 'late']
    ).count()
    absent_today = total_employees - present_today
    late_today = Attendance.objects.filter(date=today, status='late').count()
    
    # Recent attendance logs
    recent_logs = AttendanceLog.objects.select_related('employee').order_by('-timestamp')[:10]
    
    # Department-wise attendance
    dept_attendance = []
    departments = Department.objects.all()
    
    for dept in departments:
        dept_employees = Employee.objects.filter(department=dept, is_active=True)
        total_dept_employees = dept_employees.count()
        
        if total_dept_employees > 0:
            present = Attendance.objects.filter(
                employee__in=dept_employees,
                date=today,
                status__in=['present', 'late']
            ).count()
            
            absent = total_dept_employees - present
            
            dept_attendance.append({
                'employee__department__name': dept.name,
                'present': present,
                'absent': absent,
                'total': total_dept_employees
            })
    
    context = {
        'total_employees': total_employees,
        'present_today': present_today,
        'absent_today': absent_today,
        'late_today': late_today,
        'recent_logs': recent_logs,
        'dept_attendance': dept_attendance,
    }
    
    return render(request, 'attendance/dashboard.html', context)


@login_required
def live_attendance(request):
    """Live attendance marking page"""
    context = {
        'page_title': 'Live Attendance Marking',
    }
    return render(request, 'attendance/live_attendance.html', context)


@login_required
@csrf_exempt
def recognize_face(request):
    """Recognize face from camera frame with AUTO-MARK support - FIXED"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            image_data = data.get('image')
            auto_mark = data.get('auto_mark', False)
            
            print(f"[DEBUG] Auto-mark enabled: {auto_mark}")  # Debug log
            
            # Decode base64 image
            image_str = image_data.split(',')[1]
            image_bytes = base64.b64decode(image_str)
            nparr = np.frombuffer(image_bytes, np.uint8)
            img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            
            # Get all known encodings
            known_encodings = get_all_face_encodings()
            print(f"[DEBUG] Loaded {len(known_encodings)} employee encodings")  # Debug log
            
            # Recognize face
            face_service = get_face_recognition_service()
            employee_id, confidence, boxes = face_service.recognize_face(img, known_encodings)
            
            print(f"[DEBUG] Recognition result - Employee ID: {employee_id}, Confidence: {confidence}")  # Debug log
            
            if employee_id:
                try:
                    employee = Employee.objects.get(pk=int(employee_id))
                    print(f"[DEBUG] Found employee: {employee.full_name}")  # Debug log
                    
                    # Check if can mark attendance
                    can_mark, message = can_mark_attendance(employee)
                    print(f"[DEBUG] Can mark: {can_mark}, Message: {message}")  # Debug log
                    
                    response_data = {
                        'success': True,
                        'recognized': True,
                        'employee_id': employee.employee_id,
                        'employee_pk': employee.pk,
                        'employee_name': employee.full_name,
                        'confidence': float(confidence),
                        'can_mark': can_mark,
                        'message': message,
                        'boxes': boxes if boxes else []
                    }
                    
                    # AUTO-MARK: If enabled and can mark, automatically mark attendance
                    if auto_mark and can_mark:
                        print(f"[DEBUG] Attempting auto-mark for {employee.full_name}")  # Debug log
                        mark_result = auto_mark_attendance(employee.pk, confidence, img)
                        print(f"[DEBUG] Auto-mark result: {mark_result}")  # Debug log
                        
                        response_data['auto_marked'] = mark_result['success']
                        response_data['mark_message'] = mark_result['message']
                        response_data['log_type'] = mark_result.get('log_type')
                        response_data['time'] = mark_result.get('time')
                    
                    return JsonResponse(response_data)
                    
                except Employee.DoesNotExist:
                    print(f"[ERROR] Employee with ID {employee_id} not found in database")
                    return JsonResponse({
                        'success': False,
                        'message': 'Employee record not found'
                    })
            else:
                print("[DEBUG] No face recognized")  # Debug log
                return JsonResponse({
                    'success': True,
                    'recognized': False,
                    'message': 'Face not recognized',
                    'boxes': boxes if boxes else []
                })
            
        except Exception as e:
            print(f"[ERROR] Exception in recognize_face: {str(e)}")  # Debug log
            import traceback
            traceback.print_exc()
            return JsonResponse({'success': False, 'message': str(e)})
    
    return JsonResponse({'success': False, 'message': 'Invalid request method'})


@login_required
@csrf_exempt
def mark_attendance(request):
    """Mark attendance for recognized employee - FIXED VERSION"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            employee_id = data.get('employee_id')
            confidence = data.get('confidence')
            image_data = data.get('image')
            
            print(f"[DEBUG] Marking attendance for employee_id: {employee_id}")
            
            # Get employee
            employee = get_object_or_404(Employee, pk=employee_id)
            print(f"[DEBUG] Found employee: {employee.full_name}")
            
            # Check if can mark
            can_mark, message = can_mark_attendance(employee)
            print(f"[DEBUG] Can mark: {can_mark}, Message: {message}")
            
            if not can_mark:
                return JsonResponse({'success': False, 'message': message})
            
            now = timezone.now()
            today = now.date()
            current_time = now.time()
            
            # Get or create attendance record for today
            attendance, created = Attendance.objects.get_or_create(
                employee=employee,
                date=today,
                defaults={
                    'status': 'present',
                    'is_manual': False
                }
            )
            
            print(f"[DEBUG] Attendance record: created={created}, status={attendance.status}")
            
            # Determine if this is check-in or check-out
            log_type = None
            
            if not attendance.check_in_time:
                # This is a check-in
                attendance.check_in_time = current_time
                attendance.check_in_confidence = confidence
                
                # Check if late
                check_in_end = get_setting('check_in_end_time', time_class(10, 0))  # Fixed: time_class instead of time
                if current_time > check_in_end:
                    attendance.status = 'late'
                else:
                    attendance.status = 'present'
                
                log_type = 'check_in'
                attendance.save()
                
                print(f"[DEBUG] Check-in saved: time={current_time}, status={attendance.status}")
                
                response_message = f'Check-in marked successfully at {current_time.strftime("%H:%M:%S")}'
                
            elif not attendance.check_out_time:
                # This is a check-out
                attendance.check_out_time = current_time
                attendance.check_out_confidence = confidence
                
                # Status remains the same (present or late based on check-in)
                log_type = 'check_out'
                attendance.save()
                
                print(f"[DEBUG] Check-out saved: time={current_time}")
                
                response_message = f'Check-out marked successfully at {current_time.strftime("%H:%M:%S")}'
            
            else:
                # Both check-in and check-out already exist
                return JsonResponse({
                    'success': False, 
                    'message': 'Attendance already marked for today (both check-in and check-out completed)'
                })
            
            # Create attendance log entry
            log_entry = AttendanceLog.objects.create(
                employee=employee,
                timestamp=now,
                log_type=log_type,
                confidence_score=confidence,
                notes=f'Automatic attendance via face recognition'
            )
            
            print(f"[DEBUG] AttendanceLog created: id={log_entry.id}, type={log_type}")
            
            # Verify the record was saved
            verify = Attendance.objects.get(employee=employee, date=today)
            print(f"[DEBUG] Verification - Check-in: {verify.check_in_time}, Check-out: {verify.check_out_time}, Status: {verify.status}")
            
            return JsonResponse({
                'success': True,
                'message': response_message,
                'log_type': log_type,
                'time': current_time.strftime('%H:%M:%S'),
                'date': today.strftime('%Y-%m-%d'),
                'status': attendance.status
            })
            
        except Employee.DoesNotExist:
            return JsonResponse({'success': False, 'message': 'Employee not found'})
        except Exception as e:
            print(f"[ERROR] Error in mark_attendance: {str(e)}")
            import traceback
            traceback.print_exc()
            return JsonResponse({'success': False, 'message': f'Error marking attendance: {str(e)}'})
    
    return JsonResponse({'success': False, 'message': 'Invalid request method'})


@login_required
def attendance_records(request):
    """View attendance records with filters"""
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    employee_id = request.GET.get('employee')
    department_id = request.GET.get('department')
    status = request.GET.get('status')
    
    records = Attendance.objects.select_related('employee', 'employee__department').all()
    
    if start_date:
        records = records.filter(date__gte=start_date)
    if end_date:
        records = records.filter(date__lte=end_date)
    if employee_id:
        records = records.filter(employee_id=employee_id)
    if department_id:
        records = records.filter(employee__department_id=department_id)
    if status:
        records = records.filter(status=status)
    
    records = records.order_by('-date', 'employee__employee_id')
    
    from django.core.paginator import Paginator
    paginator = Paginator(records, 50)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    employees = Employee.objects.filter(is_active=True)
    departments = Department.objects.all()
    
    context = {
        'page_obj': page_obj,
        'employees': employees,
        'departments': departments,
    }
    
    return render(request, 'attendance/attendance_records.html', context)


@login_required
def settings_view(request):
    """System settings page"""
    from face_recognition_app.models import FaceEncoding
    
    if request.method == 'POST':
        # Update settings
        for key in ['check_in_start_time', 'check_in_end_time', 'check_out_start_time', 'check_out_end_time']:
            value = request.POST.get(key)
            if value:
                setting, created = SystemSettings.objects.update_or_create(
                    setting_key=key,
                    defaults={
                        'setting_value': value,
                        'data_type': 'time',
                        'description': f'{key.replace("_", " ").title()}'
                    }
                )
        
        # Update recognition thresholds
        for key in ['face_recognition_threshold', 'confidence_threshold']:
            value = request.POST.get(key)
            if value:
                setting, created = SystemSettings.objects.update_or_create(
                    setting_key=key,
                    defaults={
                        'setting_value': value,
                        'data_type': 'float',
                        'description': f'{key.replace("_", " ").title()}'
                    }
                )
        
        messages.success(request, 'Settings updated successfully')
        return redirect('settings')
    
    # Get current settings
    settings = SystemSettings.objects.all()
    settings_dict = {s.setting_key: s.get_typed_value() for s in settings}
    
    # Get system stats
    total_employees = Employee.objects.filter(is_active=True).count()
    total_faces = FaceEncoding.objects.count()
    
    context = {
        'settings': settings_dict,
        'total_employees': total_employees,
        'total_faces': total_faces,
    }
    
    return render(request, 'attendance/settings.html', context)


@login_required
def get_today_attendance_ajax(request):
    """AJAX endpoint to get today's attendance for live feed updates"""
    today = timezone.now().date()
    logs = AttendanceLog.objects.filter(
        timestamp__date=today
    ).select_related('employee').order_by('-timestamp')[:20]
    
    data = []
    for log in logs:
        data.append({
            'employee_name': log.employee.full_name,
            'employee_id': log.employee.employee_id,
            'log_type': log.get_log_type_display(),
            'timestamp': log.timestamp.strftime('%H:%M:%S'),
            'confidence': f"{log.confidence_score:.2f}"
        })
    
    return JsonResponse({'logs': data})


@login_required
def cctv_management(request):
    """CCTV camera management page"""
    cameras = CCTVCamera.objects.all()
    active_cameras = get_active_cameras()
    
    context = {
        'cameras': cameras,
        'active_cameras': active_cameras,
    }
    
    return render(request, 'attendance/cctv_management.html', context)


@login_required
@csrf_exempt
def cctv_start(request, camera_id):
    """Start monitoring a CCTV camera"""
    if request.method == 'POST':
        try:
            camera = CCTVCamera.objects.get(pk=camera_id)
            
            if camera.is_active:
                success = add_cctv_camera(
                    camera_id=str(camera.id),
                    camera_url=camera.get_full_url(),
                    camera_name=camera.name
                )
                
                if success:
                    return JsonResponse({
                        'success': True,
                        'message': f'Started monitoring {camera.name}'
                    })
                else:
                    return JsonResponse({
                        'success': False,
                        'message': 'Failed to start camera'
                    })
            else:
                return JsonResponse({
                    'success': False,
                    'message': 'Camera is not active'
                })
                
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)})
    
    return JsonResponse({'success': False, 'message': 'Invalid request'})


@login_required
@csrf_exempt
def cctv_stop(request, camera_id):
    """Stop monitoring a CCTV camera"""
    if request.method == 'POST':
        try:
            success = remove_cctv_camera(str(camera_id))
            
            if success:
                return JsonResponse({
                    'success': True,
                    'message': 'Camera monitoring stopped'
                })
            else:
                return JsonResponse({
                    'success': False,
                    'message': 'Camera not found or already stopped'
                })
                
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)})
    
    return JsonResponse({'success': False, 'message': 'Invalid request'})