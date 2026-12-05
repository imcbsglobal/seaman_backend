import uuid
from datetime import datetime, timedelta, timezone

import jwt
from django.conf import settings

# Token lifetimes
ACCESS_TOKEN_LIFETIME_MINUTES = 60  # 60 minutes - access token
REFRESH_TOKEN_LIFETIME_DAYS = 30    # 30 days - refresh token


def make_access_token(*, role, username, client_id=None):
    """
    Create a short-lived access token (15 minutes).
    Used for API requests.
    """
    now = datetime.now(timezone.utc)
    jti = uuid.uuid4().hex
    payload = {
        "type": "access",
        "role": role,
        "username": username,
        "client_id": client_id,
        "jti": jti,
        "iat": now,
        "exp": now + timedelta(minutes=ACCESS_TOKEN_LIFETIME_MINUTES),
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm="HS256"), jti


def make_refresh_token(*, role, username, client_id=None, access_token_jti=None):
    """
    Create a longer-lived refresh token (7 days).
    Used only to obtain new access tokens.
    Cannot be used for API requests directly.
    """
    now = datetime.now(timezone.utc)
    jti = uuid.uuid4().hex
    payload = {
        "type": "refresh",
        "role": role,
        "username": username,
        "client_id": client_id,
        "jti": jti,
        "access_token_jti": access_token_jti,
        "iat": now,
        "exp": now + timedelta(days=REFRESH_TOKEN_LIFETIME_DAYS),
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm="HS256"), jti


def make_token_pair(*, role, username, client_id=None):
    """
    Create both access and refresh tokens.
    Returns: (access_token, refresh_token, access_jti, refresh_jti)
    """
    access_token, access_jti = make_access_token(
        role=role, username=username, client_id=client_id
    )
    refresh_token, refresh_jti = make_refresh_token(
        role=role, username=username, client_id=client_id, access_token_jti=access_jti
    )
    return access_token, refresh_token, access_jti, refresh_jti


def read_token(token):
    """
    Decode and validate JWT token.
    Returns the payload if valid, raises jwt.PyJWTError if invalid.
    """
    return jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])


def verify_token_type(payload, expected_type):
    """
    Verify token is of the expected type (access or refresh).
    """
    return payload.get("type") == expected_type