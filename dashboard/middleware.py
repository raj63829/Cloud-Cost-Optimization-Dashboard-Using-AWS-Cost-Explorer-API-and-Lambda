"""Custom middleware for security and logging."""

import logging
from django.http import HttpRequest
from django.utils.deprecation import MiddlewareMixin

logger = logging.getLogger(__name__)


class RequestLoggingMiddleware(MiddlewareMixin):
    """Log all requests to the application."""
    
    def process_request(self, request: HttpRequest):
        """Log incoming requests."""
        logger.info(
            f"Request: {request.method} {request.path} from {request.META.get('REMOTE_ADDR')}"
        )
        return None
    
    def process_response(self, request: HttpRequest, response):
        """Log response status."""
        logger.info(
            f"Response: {response.status_code} for {request.method} {request.path}"
        )
        return response


class SecurityHeadersMiddleware(MiddlewareMixin):
    """Add security headers to responses."""
    
    def process_response(self, request: HttpRequest, response):
        """Add security headers."""
        # Prevent clickjacking
        response['X-Frame-Options'] = 'SAMEORIGIN'
        
        # Prevent MIME type sniffing
        response['X-Content-Type-Options'] = 'nosniff'
        
        # Enable XSS protection
        response['X-XSS-Protection'] = '1; mode=block'
        
        # Content Security Policy
        response['Content-Security-Policy'] = (
            "default-src 'self'; "
            "script-src 'self' 'unsafe-inline' cdn.jsdelivr.net cdnjs.cloudflare.com; "
            "style-src 'self' 'unsafe-inline' cdn.jsdelivr.net cdnjs.cloudflare.com; "
            "img-src 'self' data: https:; "
            "font-src 'self' cdnjs.cloudflare.com; "
            "connect-src 'self';"
        )
        
        # Referrer policy
        response['Referrer-Policy'] = 'strict-origin-when-cross-origin'
        
        return response


class AuditMiddleware(MiddlewareMixin):
    """Audit middleware for tracking user actions."""
    
    def process_request(self, request: HttpRequest):
        """Store request details for audit logging."""
        request.audit_data = {
            'user': str(request.user),
            'method': request.method,
            'path': request.path,
            'ip_address': self.get_client_ip(request),
        }
        return None
    
    @staticmethod
    def get_client_ip(request: HttpRequest) -> str:
        """Get client IP address from request."""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip
