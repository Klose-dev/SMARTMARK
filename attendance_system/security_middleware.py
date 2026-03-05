from django.utils.deprecation import MiddlewareMixin
from django.http import HttpResponseBadRequest
from django.shortcuts import redirect
from django.contrib import messages
import logging
import re

logger = logging.getLogger(__name__)


class SecurityHeadersMiddleware(MiddlewareMixin):
    """Add security headers to protect against XSS, Clickjacking, and MIME type sniffing"""
    
    def process_response(self, request, response):
        """Add security headers to response"""
        
        # Prevent MIME type sniffing
        response['X-Content-Type-Options'] = 'nosniff'
        
        # Prevent Clickjacking
        response['X-Frame-Options'] = 'DENY'
        
        # XSS Protection
        response['X-XSS-Protection'] = '1; mode=block'
        
        # Content Security Policy - Strict but flexible
        response['Content-Security-Policy'] = (
            "default-src 'self'; "
            "script-src 'self' 'unsafe-inline' cdn.jsdelivr.net; "
            "style-src 'self' 'unsafe-inline' cdn.jsdelivr.net; "
            "img-src 'self' data: https:; "
            "font-src 'self' cdn.jsdelivr.net; "
            "connect-src 'self'; "
            "frame-ancestors 'none'; "
            "base-uri 'self'; "
            "form-action 'self'"
        )
        
        # Referrer Policy
        response['Referrer-Policy'] = 'strict-origin-when-cross-origin'
        
        # Permissions Policy (Feature Policy)
        response['Permissions-Policy'] = (
            'geolocation=(), '
            'microphone=(), '
            'camera=(), '
            'payment=(), '
            'usb=(), '
            'magnetometer=(), '
            'gyroscope=()'
        )
        
        return response


class SQLInjectionProtectionMiddleware(MiddlewareMixin):
    """Detect and block common SQL injection patterns"""
    
    # Common SQL injection patterns
    SQL_INJECTION_PATTERNS = [
        r"(\bunion\b.*\bselect\b)",
        r"(\bor\b\s+1\s*=\s*1)",
        r"(\bdrop\b\s+\btable\b)",
        r"(\bdelete\b\s+\bfrom\b)",
        r"(\binsert\b\s+\binto\b)",
        r"(\bupdate\b\s+\bset\b)",
        r"(\bexec\b\s*\()",
        r"(\bscript\b|<\s*script)",
        r"(--\s*$)",
        r"(;\s*drop)",
        r"(;\s*delete)",
        r"('.*'.*or.*')",
    ]
    
    def process_request(self, request):
        """Check request for SQL injection patterns"""
        
        # Check GET parameters
        for key, value in request.GET.items():
            if self._check_sql_injection(value):
                logger.warning(
                    f"Potential SQL injection detected in GET parameter '{key}' "
                    f"from IP {self._get_client_ip(request)}"
                )
                # Friendly message for development: inform the user and redirect back
                try:
                    messages.error(request, 'Stop — suspicious input detected. Please remove any SQL or script payloads and try again.')
                    return redirect(request.META.get('HTTP_REFERER', '/'))
                except Exception:
                    return HttpResponseBadRequest('Invalid request')
        
        # Check POST data
        if request.method == 'POST':
            for key, value in request.POST.items():
                if isinstance(value, str) and self._check_sql_injection(value):
                    logger.warning(
                        f"Potential SQL injection detected in POST parameter '{key}' "
                        f"from IP {self._get_client_ip(request)}"
                    )
                    try:
                        messages.error(request, 'Stop — suspicious input detected. Please remove any SQL or script payloads and try again.')
                        return redirect(request.META.get('HTTP_REFERER', '/'))
                    except Exception:
                        return HttpResponseBadRequest('Invalid request')
        
        return None
    
    @staticmethod
    def _check_sql_injection(value):
        """Check if value contains SQL injection patterns"""
        if not isinstance(value, str):
            return False
        
        # Normalize the value
        normalized = value.lower().strip()
        
        for pattern in SQLInjectionProtectionMiddleware.SQL_INJECTION_PATTERNS:
            if re.search(pattern, normalized):
                return True
        
        return False
    
    @staticmethod
    def _get_client_ip(request):
        """Get client IP from request"""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip


class XSSProtectionMiddleware(MiddlewareMixin):
    """Additional XSS protection beyond Django's built-in escaping"""
    
    # Characters that should be encoded in context-dependent ways
    DANGEROUS_PATTERNS = [
        r'<script[^>]*>.*?</script>',
        r'javascript:',
        r'on\w+\s*=',  # Event handlers like onclick=
        r'<iframe[^>]*>',
        r'<object[^>]*>',
        r'<embed[^>]*>',
    ]
    
    def process_request(self, request):
        """Check request for XSS patterns"""
        
        # Check GET parameters
        for key, value in request.GET.items():
            if isinstance(value, str) and self._check_xss(value):
                logger.warning(
                    f"Potential XSS detected in GET parameter '{key}' "
                    f"from IP {self._get_client_ip(request)}"
                )
                try:
                    messages.error(request, 'Stop — suspicious input detected. Please remove any potentially malicious content and try again.')
                    return redirect(request.META.get('HTTP_REFERER', '/'))
                except Exception:
                    return HttpResponseBadRequest('Invalid request')
        
        # Check POST data
        if request.method == 'POST':
            for key, value in request.POST.items():
                if isinstance(value, str) and self._check_xss(value):
                    logger.warning(
                        f"Potential XSS detected in POST parameter '{key}' "
                        f"from IP {self._get_client_ip(request)}"
                    )
                    try:
                        messages.error(request, 'Stop — suspicious input detected. Please remove any potentially malicious content and try again.')
                        return redirect(request.META.get('HTTP_REFERER', '/'))
                    except Exception:
                        return HttpResponseBadRequest('Invalid request')
        
        return None
    
    @staticmethod
    def _check_xss(value):
        """Check if value contains XSS patterns"""
        lower_value = value.lower()
        
        for pattern in XSSProtectionMiddleware.DANGEROUS_PATTERNS:
            if re.search(pattern, lower_value, re.IGNORECASE):
                return True
        
        return False
    
    @staticmethod
    def _get_client_ip(request):
        """Get client IP from request"""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip
