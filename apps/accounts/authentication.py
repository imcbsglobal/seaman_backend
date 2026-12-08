import jwt
from rest_framework.authentication import BaseAuthentication, get_authorization_header
from rest_framework.exceptions import AuthenticationFailed

from .models import LoginToken
from .tokens import read_token, verify_token_type


class TokenUser:
    is_authenticated = True

    def __init__(self, payload):
        self.role = payload["role"]
        self.username = payload["username"]
        self.client_id = payload.get("client_id")
        self.jti = payload.get("jti")
        # Required for throttling and other DRF utilities
        self.pk = None
        self.id = None


class BearerTokenAuthentication(BaseAuthentication):
    """
    Token authentication using JWT bearer tokens (access tokens only).
    
    Strategy:
    - Only accepts "access" type tokens
    - Validates token signature and expiration
    - Checks token is still valid in database (not logged out)
    - Rejects "refresh" tokens (must use refresh endpoint)
    """
    
    def authenticate(self, request):
        parts = get_authorization_header(request).split()
        if len(parts) != 2 or parts[0].lower() != b"bearer":
            return None
        
        try:
            payload = read_token(parts[1].decode())
        except jwt.PyJWTError:
            raise AuthenticationFailed("Invalid token.")

        # Verify it's an access token (not refresh)
        if not verify_token_type(payload, "access"):
            raise AuthenticationFailed("Token is not an access token.")

        # Check if token is still valid (not logged out)
        jti = payload.get("jti")
        if jti:
            try:
                token_record = LoginToken.objects.get(
                    token_jti=jti,
                    token_type="access"
                )
                if not token_record.is_valid_token():
                    raise AuthenticationFailed("Token has been invalidated (logged out).")
            except LoginToken.DoesNotExist:
                raise AuthenticationFailed("Token not found.")
        
        return TokenUser(payload), None