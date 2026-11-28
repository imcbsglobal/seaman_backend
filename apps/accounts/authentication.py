import jwt
from rest_framework.authentication import BaseAuthentication, get_authorization_header
from rest_framework.exceptions import AuthenticationFailed

from .models import LoginToken
from .tokens import read_token


class TokenUser:
    is_authenticated = True

    def __init__(self, payload):
        self.role = payload["role"]
        self.username = payload["username"]
        self.client_id = payload.get("client_id")
        self.jti = payload.get("jti")


class BearerTokenAuthentication(BaseAuthentication):
    def authenticate(self, request):
        parts = get_authorization_header(request).split()
        if len(parts) != 2 or parts[0].lower() != b"bearer":
            return None
        try:
            payload = read_token(parts[1].decode())
        except jwt.PyJWTError:
            raise AuthenticationFailed("Invalid token.")

        # Check if token is still valid (not logged out)
        jti = payload.get("jti")
        if jti:
            try:
                token_record = LoginToken.objects.get(token_jti=jti)
                if not token_record.is_valid():
                    raise AuthenticationFailed("Token has been invalidated (logged out).")
            except LoginToken.DoesNotExist:
                raise AuthenticationFailed("Token not found.")
        
        return TokenUser(payload), None