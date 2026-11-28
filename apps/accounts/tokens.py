import uuid
from datetime import datetime, timedelta, timezone

import jwt
from django.conf import settings


def make_token(*, role, username, client_id=None):
    now = datetime.now(timezone.utc)
    jti = uuid.uuid4().hex
    payload = {
        "role": role,
        "username": username,
        "client_id": client_id,
        "jti": jti,
        "iat": now,
        "exp": now + timedelta(hours=settings.TOKEN_LIFETIME_HOURS),
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm="HS256"), jti


def read_token(token):
    return jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])