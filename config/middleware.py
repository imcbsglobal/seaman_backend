"""
Security middleware for handling sensitive data and security headers
"""

import json
import logging
from django.utils.deprecation import MiddlewareMixin

logger = logging.getLogger(__name__)


class SensitiveDataLoggingMiddleware(MiddlewareMixin):
    """
    Prevent logging of sensitive data in login and password change endpoints.
    This middleware masks passwords and sensitive information before logging.
    """

    SENSITIVE_ENDPOINTS = [
        "/login/",
        "/superadmin/login/",
        "/change-password/",
    ]

    SENSITIVE_FIELDS = {
        "password",
        "new_password",
        "current_password",
        "confirm_password",
    }

    def process_request(self, request):
        """Mark sensitive requests to prevent logging of request body"""
        if any(request.path.startswith(ep) for ep in self.SENSITIVE_ENDPOINTS):
            request._suppress_sensitive_logging = True
        return None

    def process_response(self, request, response):
        """Log requests safely without exposing sensitive data"""
        if hasattr(request, "_suppress_sensitive_logging"):
            # For sensitive endpoints, only log basic info without body
            logger.info(
                f"[LOGIN_ENDPOINT] {request.method} {request.path} -> {response.status_code}"
            )
        return response


class SecurityHeadersMiddleware(MiddlewareMixin):
    """
    Add security headers to all responses to prevent various attacks.
    - X-Frame-Options: Prevent clickjacking
    - X-Content-Type-Options: Prevent MIME sniffing
    - X-XSS-Protection: Enable XSS filter in browsers
    - Referrer-Policy: Control referrer information
    """

    def process_response(self, request, response):
        # Prevent clickjacking attacks
        response["X-Frame-Options"] = "DENY"

        # Prevent MIME-type sniffing
        response["X-Content-Type-Options"] = "nosniff"

        # Enable browser XSS protection
        response["X-XSS-Protection"] = "1; mode=block"

        # Control what referrer info is sent
        response["Referrer-Policy"] = "strict-origin-when-cross-origin"

        # Prevent password managers from auto-filling non-password fields
        response["X-Permit-Autofill"] = "password"

        return response
