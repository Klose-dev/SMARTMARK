from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse, StreamingHttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.core.files.base import ContentFile
import base64
import json
from employees.models import Employee
from .models import FaceEncoding
from .services.face_recognition_service import get_face_recognition_service
import cv2
import numpy as np
from datetime import datetime


face_service = get_face_recognition_service()


@login_required
@csrf_exempt
def capture_face_image(request):
    """Capture and save face image with encoding"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            employee_id = data.get('employee_id')
            image_data = data.get('image')
            
            employee = get_object_or_404(Employee, pk=employee_id)
            
            # Decode base64 image
            image_str = image_data.split(',')[1]
            image_bytes = base64.b64decode(image_str)
            nparr = np.frombuffer(image_bytes, np.uint8)
            img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            
            # Validate face quality
            is_valid, message = face_service.validate_face_quality(img)
            if not is_valid:
                return JsonResponse({'success': False, 'message': message})
            
            # Extract face encoding
            encoding = face_service.extract_face_encoding(img)
            if encoding is None:
                return JsonResponse({'success': False, 'message': 'Could not extract face features'})
            
            # Serialize encoding
            encoding_bytes = face_service.serialize_encoding(encoding)
            
            # Save image and encoding
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"{employee.employee_id}_{timestamp}.jpg"
            
            # Convert numpy array to bytes for Django file
            _, buffer = cv2.imencode('.jpg', img)
            image_file = ContentFile(buffer.tobytes(), name=filename)
            
            # Create FaceEncoding record
            face_encoding = FaceEncoding.objects.create(
                employee=employee,
                encoding_data=encoding_bytes,
                image=image_file,
                quality_score=0.95  # You can implement actual quality scoring
            )
            
            # If this is the first encoding, make it primary
            if employee.face_encodings.count() == 1:
                face_encoding.is_primary = True
                face_encoding.save()
            
            return JsonResponse({
                'success': True,
                'message': 'Face captured successfully',
                'encoding_id': face_encoding.id,
                'count': employee.face_encodings.count()
            })
            
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)})
    
    return JsonResponse({'success': False, 'message': 'Invalid request method'})


@login_required
def delete_face_encoding(request, pk):
    """Delete a face encoding"""
    face_encoding = get_object_or_404(FaceEncoding, pk=pk)
    employee_id = face_encoding.employee.pk
    face_encoding.delete()
    
    return JsonResponse({'success': True, 'message': 'Face image deleted'})
