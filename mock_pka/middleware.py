"""
Middleware for PhilHealth Mock PKA System.
Handles API logging and request/response tracking.
"""
import json
import time
from django.utils.deprecation import MiddlewareMixin
from .models import APILog, MockAccessToken


class APILoggingMiddleware(MiddlewareMixin):
    """
    Middleware to log all API requests and responses.
    """

    def process_request(self, request):
        """Store request start time."""
        request._api_start_time = time.time()

    def process_response(self, request, response):
        """Log API request/response after processing."""
        # Only log API endpoints
        if not request.path.startswith('/api/'):
            return response

        # Skip admin and static
        if '/admin/' in request.path or '/static/' in request.path:
            return response

        try:
            # Calculate duration
            duration_ms = 0
            if hasattr(request, '_api_start_time'):
                duration_ms = int((time.time() - request._api_start_time) * 1000)

            # Get request body
            try:
                request_body = request.body.decode('utf-8')[:5000]  # Limit size
            except Exception:
                request_body = ''

            # Get response body
            try:
                if hasattr(response, 'content'):
                    response_body = response.content.decode('utf-8')[:5000]  # Limit size
                else:
                    response_body = ''
            except Exception:
                response_body = ''

            # Determine success
            success = 200 <= response.status_code < 400

            # Get error message if any
            error_message = ''
            if not success and response_body:
                try:
                    resp_data = json.loads(response_body)
                    if 'error' in resp_data:
                        error_message = resp_data['error'].get('message', '')
                except Exception:
                    pass

            # Get facility from token if authenticated
            facility = None
            auth_header = request.headers.get('Authorization', '')
            if auth_header.startswith('Bearer '):
                token_string = auth_header[7:]
                try:
                    token = MockAccessToken.objects.select_related('facility').get(token=token_string)
                    facility = token.facility
                except MockAccessToken.DoesNotExist:
                    pass

            # Get client IP
            ip_address = self.get_client_ip(request)

            # Create log entry
            APILog.objects.create(
                endpoint=request.path,
                method=request.method,
                facility=facility,
                request_body=request_body,
                response_body=response_body,
                status_code=response.status_code,
                ip_address=ip_address,
                user_agent=request.headers.get('User-Agent', '')[:500],
                duration_ms=duration_ms,
                success=success,
                error_message=error_message,
            )

        except Exception as e:
            # Don't let logging errors break the API
            print(f"API Logging error: {e}")

        return response

    def get_client_ip(self, request):
        """Extract client IP from request."""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0].strip()
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip
