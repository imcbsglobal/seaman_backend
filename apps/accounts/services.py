import hmac
import re
from urllib.parse import quote

import requests
from django.conf import settings

TIMEOUT = 10
USER_KEYS = ("username", "user_name", "user", "login", "name")
PASS_KEYS = ("password", "pass", "pwd")

FIELD_MAP = {
    "company": ("company", "companyname"),
    "corporate": ("corporate", "corporatename"),
    "corporate_id": ("corporateid",),
    "branch": ("branch", "branchname"),
    "place": ("place",),
    "client_id": ("clientid",),
    "app_type": ("apptype",),
}


class ExternalServiceError(Exception):
    pass


def _parse_text(text):
    """Parse 'Key : Value' lines into a dict."""
    out = {}
    for line in text.splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            if k.strip():
                out[k.strip()] = v.strip()
    return out


def _get_json(url):
    try:
        res = requests.get(url, timeout=TIMEOUT)
        res.raise_for_status()
    except requests.RequestException as exc:
        raise ExternalServiceError("Could not reach the authentication service.") from exc
    try:
        return res.json()
    except ValueError:
        parsed = _parse_text(res.text)
        if parsed:
            return parsed
        raise ExternalServiceError("Unexpected response from the authentication service.")


def _iter_dicts(data):
    """Yield every dict found anywhere in a JSON structure."""
    if isinstance(data, dict):
        yield data
        for v in data.values():
            yield from _iter_dicts(v)
    elif isinstance(data, list):
        for item in data:
            yield from _iter_dicts(item)


def _norm(key):
    return re.sub(r"[^a-z0-9]", "", str(key).lower())


def _pick(d, keys):
    lowered = {str(k).lower(): v for k, v in d.items()}
    for k in keys:
        if k in lowered and lowered[k] is not None:
            return str(lowered[k])
    return None


def _same(a, b):
    return hmac.compare_digest(a.encode(), b.encode())


def verify_superadmin(username, password):
    """True if username/password match an entry from the superadmin API."""
    data = _get_json(settings.SUPERADMIN_API_URL)
    for d in _iter_dicts(data):
        u, p = _pick(d, USER_KEYS), _pick(d, PASS_KEYS)
        if u is not None and p is not None and _same(u, username) and _same(p, password):
            return True
    return False


def _extract_client(d):
    validity = d.get("license_validity") or {}
    return {
        "client_id": str(d.get("client_id", "")),
        "company": str(d.get("customer_name", "")),
        "package": str(d.get("package", "")),
        "status": str(d.get("status", "")),
        "expiry_date": str(validity.get("expiry_date", "")),
        "remaining_days": validity.get("remaining_days"),
        "is_expired": bool(validity.get("is_expired", False)),
        "license_key": str(d.get("license_key", "")),
    }


def fetch_client(client_id):
    """Return client details from the licensing API, or None if the Client ID isn't listed."""
    cid = client_id.strip().lower()
    data = _get_json(settings.LICENSE_URL)
    for d in _iter_dicts(data):
        if "client_id" in d and str(d["client_id"]).lower() == cid:
            return _extract_client(d)
    return None


def verify_license(client_id):
    info = fetch_client(client_id)
    return info is not None and info["status"].lower() == "active" and not info["is_expired"]