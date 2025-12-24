from django.utils.deprecation import MiddlewareMixin
from attendance.models import AuditLog
import json


class AuditLogMiddleware(MiddlewareMixin):
    """Middleware to log user actions"""
    
    def process_response(self, request, response):
        if request.user.is_authenticated and request.method in ['POST', 'PUT', 'DELETE']:
            # Get client IP
            x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
            if x_forwarded_for:
                ip_address = x_forwarded_for.split(',')[0]
            else:
                ip_address = request.META.get('REMOTE_ADDR')
            
            # Determine action
            action_map = {
                'POST': 'create',
                'PUT': 'update',
                'DELETE': 'delete'
            }
            
            # Log the action
            try:
                AuditLog.objects.create(
                    user=request.user,
                    action=action_map.get(request.method, 'unknown'),
                    table_name=request.path.split('/')[1] if len(request.path.split('/')) > 1 else '',
                    ip_address=ip_address,
                    user_agent=request.META.get('HTTP_USER_AGENT', '')[:200]
                )
            except:
                pass  # Don't break the request if logging fails
        
        return response

