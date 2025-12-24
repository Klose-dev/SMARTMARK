import cv2
import threading
import time
from queue import Queue
from django.utils import timezone
from datetime import datetime, timedelta
from attendance.models import Attendance, AttendanceLog
from employees.models import Employee
from .face_recognition_service import get_face_recognition_service
import logging

logger = logging.getLogger('face_recognition')


class CCTVCameraService:
    """
    Service for connecting and processing CCTV camera feeds
    Supports RTSP, HTTP streams, and IP cameras
    """
    
    def __init__(self, camera_url, camera_name="CCTV Camera"):
        """
        Initialize CCTV camera service
        
        Args:
            camera_url: Camera stream URL (RTSP, HTTP, or device index)
                       Examples:
                       - RTSP: "rtsp://username:password@192.168.1.100:554/stream"
                       - HTTP: "http://192.168.1.100:8080/video"
                       - USB: 0, 1, 2 (device index)
            camera_name: Friendly name for the camera
        """
        self.camera_url = camera_url
        self.camera_name = camera_name
        self.camera = None
        self.is_running = False
        self.face_service = get_face_recognition_service()
        self.frame_queue = Queue(maxsize=5)
        self.last_recognition_time = {}  # Track last recognition per employee
        self.recognition_cooldown = 300  # 5 minutes cooldown between recognitions
        
    
    def connect(self):
        """Connect to CCTV camera"""
        try:
            self.camera = cv2.VideoCapture(self.camera_url)
            
            # Set camera properties for better performance
            self.camera.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            self.camera.set(cv2.CAP_PROP_FPS, 15)
            
            if not self.camera.isOpened():
                raise Exception(f"Failed to connect to camera: {self.camera_url}")
            
            logger.info(f"Connected to {self.camera_name}: {self.camera_url}")
            return True
            
        except Exception as e:
            logger.error(f"Error connecting to camera: {str(e)}")
            return False
    
    
    def disconnect(self):
        """Disconnect from camera"""
        self.is_running = False
        if self.camera:
            self.camera.release()
            logger.info(f"Disconnected from {self.camera_name}")
    
    
    def start_monitoring(self, known_encodings):
        """
        Start monitoring camera feed for face recognition
        
        Args:
            known_encodings: Dictionary of known face encodings
        """
        if not self.connect():
            return False
        
        self.is_running = True
        
        # Start frame capture thread
        capture_thread = threading.Thread(target=self._capture_frames)
        capture_thread.daemon = True
        capture_thread.start()
        
        # Start recognition thread
        recognition_thread = threading.Thread(
            target=self._process_frames, 
            args=(known_encodings,)
        )
        recognition_thread.daemon = True
        recognition_thread.start()
        
        logger.info(f"Started monitoring on {self.camera_name}")
        return True
    
    
    def _capture_frames(self):
        """Capture frames from camera (runs in separate thread)"""
        frame_skip = 2  # Process every 2nd frame for better performance
        frame_count = 0
        
        while self.is_running:
            try:
                ret, frame = self.camera.read()
                
                if not ret:
                    logger.warning(f"Failed to read frame from {self.camera_name}")
                    time.sleep(1)
                    continue
                
                frame_count += 1
                
                # Skip frames for performance
                if frame_count % frame_skip != 0:
                    continue
                
                # Add frame to queue if not full
                if not self.frame_queue.full():
                    self.frame_queue.put(frame)
                
            except Exception as e:
                logger.error(f"Error capturing frame: {str(e)}")
                time.sleep(1)
    
    
    def _process_frames(self, known_encodings):
        """Process frames for face recognition (runs in separate thread)"""
        while self.is_running:
            try:
                if self.frame_queue.empty():
                    time.sleep(0.1)
                    continue
                
                frame = self.frame_queue.get()
                
                # Recognize faces in frame
                results = self.face_service.recognize_multiple_faces(frame, known_encodings)
                
                # Process each recognized face
                for result in results:
                    employee_id = result['employee_id']
                    confidence = result['confidence']
                    
                    # Check cooldown period
                    if self._should_process_recognition(employee_id):
                        self._auto_mark_from_cctv(employee_id, confidence)
                        self.last_recognition_time[employee_id] = time.time()
                
            except Exception as e:
                logger.error(f"Error processing frame: {str(e)}")
                time.sleep(0.5)
    
    
    def _should_process_recognition(self, employee_id):
        """Check if enough time has passed since last recognition"""
        if employee_id not in self.last_recognition_time:
            return True
        
        time_since_last = time.time() - self.last_recognition_time[employee_id]
        return time_since_last >= self.recognition_cooldown
    
    
    def _auto_mark_from_cctv(self, employee_id, confidence):
        """
        Automatically mark attendance from CCTV recognition
        
        Args:
            employee_id: Employee database ID (as string)
            confidence: Recognition confidence score
        """
        try:
            employee = Employee.objects.get(pk=int(employee_id))
            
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
            from attendance.views import get_setting
            from datetime import time as dt_time
            
            check_in_end = get_setting('check_in_end_time', dt_time(10, 0))
            check_out_start = get_setting('check_out_start_time', dt_time(16, 0))
            
            marked = False
            
            if not attendance.check_in_time:
                # Mark check-in
                attendance.check_in_time = current_time
                attendance.check_in_confidence = confidence
                
                if current_time > check_in_end:
                    attendance.status = 'late'
                else:
                    attendance.status = 'present'
                
                attendance.save()
                
                # Create log
                AttendanceLog.objects.create(
                    employee=employee,
                    timestamp=now,
                    log_type='check_in',
                    confidence_score=confidence,
                    notes=f'Auto-marked from {self.camera_name}'
                )
                
                marked = True
                logger.info(f"Auto check-in: {employee.full_name} via {self.camera_name}")
                
            elif not attendance.check_out_time and current_time >= check_out_start:
                # Mark check-out (only during check-out window)
                check_in_datetime = datetime.combine(today, attendance.check_in_time)
                time_diff = (now - timezone.make_aware(check_in_datetime)).total_seconds() / 3600
                
                if time_diff >= 6:  # Minimum 6 hours gap
                    attendance.check_out_time = current_time
                    attendance.check_out_confidence = confidence
                    attendance.save()
                    
                    # Create log
                    AttendanceLog.objects.create(
                        employee=employee,
                        timestamp=now,
                        log_type='check_out',
                        confidence_score=confidence,
                        notes=f'Auto-marked from {self.camera_name}'
                    )
                    
                    marked = True
                    logger.info(f"Auto check-out: {employee.full_name} via {self.camera_name}")
            
            return marked
            
        except Exception as e:
            logger.error(f"Error auto-marking from CCTV: {str(e)}")
            return False


# Global CCTV service instances
_cctv_services = {}


def add_cctv_camera(camera_id, camera_url, camera_name):
    """
    Add and start monitoring a CCTV camera
    
    Args:
        camera_id: Unique identifier for the camera
        camera_url: Camera stream URL
        camera_name: Friendly name for the camera
    
    Returns:
        bool: True if camera started successfully
    """
    global _cctv_services
    
    if camera_id in _cctv_services:
        logger.warning(f"Camera {camera_id} already exists")
        return False
    
    service = CCTVCameraService(camera_url, camera_name)
    
    # Load known encodings
    from attendance.views import get_all_face_encodings
    known_encodings = get_all_face_encodings()
    
    if service.start_monitoring(known_encodings):
        _cctv_services[camera_id] = service
        return True
    
    return False


def remove_cctv_camera(camera_id):
    """Stop and remove a CCTV camera"""
    global _cctv_services
    
    if camera_id in _cctv_services:
        _cctv_services[camera_id].disconnect()
        del _cctv_services[camera_id]
        return True
    
    return False


def get_active_cameras():
    """Get list of active CCTV cameras"""
    global _cctv_services
    return list(_cctv_services.keys())
