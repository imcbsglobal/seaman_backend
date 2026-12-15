import requests
from django.conf import settings

from .services import ExternalServiceError

TIMEOUT = 10  # Reduced from 15 for faster failure


def _request(method, path, **kwargs):
    import sys
    url = f"{settings.CENTRAL_BASE_URL.rstrip('/')}{path}"
    
    # Safe logging - hide sensitive data in request body
    body_preview = "***REDACTED***"
    if method == "POST" and path in ["/api/user-login/", "/api/user-master/"]:
        body_preview = "***REDACTED - SENSITIVE ENDPOINT***"
    elif "json" in kwargs:
        try:
            body = kwargs["json"]
            if isinstance(body, dict) and "password" in body:
                body_preview = {k: ("***" if k == "password" else v) for k, v in body.items()}
            else:
                body_preview = body
        except:
            body_preview = "***ERROR LOGGING BODY***"
    
    print(f"[_REQUEST] {method} {url} body={body_preview}", file=sys.stderr)
    
    try:
        res = requests.request(method, url, timeout=TIMEOUT, **kwargs)
        print(f"[_REQUEST] Response status: {res.status_code}", file=sys.stderr)
        return res
    except requests.RequestException as exc:
        print(f"[_REQUEST] RequestException: {type(exc).__name__}: {str(exc)}", file=sys.stderr)
        raise ExternalServiceError("Could not reach the central server.") from exc
    except Exception as exc:
        print(f"[_REQUEST] Unexpected error: {type(exc).__name__}: {str(exc)}", file=sys.stderr)
        raise


def _get_list(path, params=None):
    res = _request("GET", path, params=params)
    if not res.ok:
        raise ExternalServiceError(f"Central server returned {res.status_code}.")
    try:
        data = res.json()
    except ValueError:
        raise ExternalServiceError("Unexpected response from the central server.")
    if not isinstance(data, list) or any(not isinstance(item, dict) for item in data):
        raise ExternalServiceError("Unexpected response from the central server.")
    return data


def _same(a, b):
    return str(a or "").strip().lower() == str(b or "").strip().lower()


def central_login(client_id, username, password):
    """Returns (ok, message). Raises ExternalServiceError if central is unavailable."""
    res = _request(
        "POST",
        "/api/user-login/",
        json={
            "client_id": client_id,
            "username": username,
            "password": password,
            "project": settings.CENTRAL_PROJECT,
        },
    )
    try:
        data = res.json()
    except ValueError:
        raise ExternalServiceError("Unexpected response from the central server.")
    if res.status_code == 503:
        raise ExternalServiceError(data.get("message") or "The central server is unavailable.")
    return bool(data.get("success")), data.get("message") or "Login failed."


def fetch_company(client_id):
    for c in _get_list("/api/company-master/", {"client_id": client_id}):
        if _same(c.get("client_id"), client_id):
            return c
    return None


def fetch_user(client_id, username):
    for u in _get_list("/api/user-master/", {"client_id": client_id}):
        if _same(u.get("client_id"), client_id) and str(u.get("username", "")) == username:
            return u
    return None


def fetch_open_year(client_id):
    for y in fetch_financial_years(client_id):
        if str(y.get("status", "")).upper() == "OPEN":
            return y
    return None


def fetch_financial_years(client_id):
    """Return all central financial years for this client, including closed years."""
    years = _get_list("/api/financial-year/customer-wise/", {"client_id": client_id})
    return [year for year in years if _same(year.get("client_id"), client_id)]


def _patch(path, payload):
    res = _request("PATCH", path, json=payload)
    if res.status_code == 503:
        raise ExternalServiceError("The central server is unavailable.")
    try:
        data = res.json()
    except ValueError:
        data = {}
    return res.status_code, data


def patch_company(company_id, payload):
    return _patch(f"/api/company-master/{company_id}/", payload)


def patch_user(user_id, payload):
    return _patch(f"/api/user-master/{user_id}/", payload)


# ========== Tax Master Integration ==========

def post_tax_to_central(client_id, tax_data, tax_type="india"):
    """
    Post a tax record to the central API.
    tax_type: "india" or "other"
    Returns (status_code, response_data)
    """
    endpoint = f"/api/tax-master/{tax_type}/"
    tax_data["client_id"] = client_id
    res = _request("POST", endpoint, json=tax_data)
    try:
        data = res.json()
    except ValueError:
        data = {}
    return res.status_code, data


def put_tax_to_central(client_id, tax_id, tax_data, tax_type="india"):
    """
    Update a tax record in the central API.
    """
    endpoint = f"/api/tax-master/{tax_type}/"
    tax_data["client_id"] = client_id
    tax_data["id"] = tax_id
    res = _request("PUT", endpoint, json=tax_data)
    try:
        data = res.json()
    except ValueError:
        data = {}
    return res.status_code, data


def delete_tax_from_central(tax_id, tax_type="india"):
    """
    Delete a tax record from the central API.
    Returns status_code (should be 204)
    """
    endpoint = f"/api/tax-master/{tax_type}/{tax_id}/"
    res = _request("DELETE", endpoint)
    return res.status_code


# ========== Currency Master Integration ==========

def post_currency_to_central(client_id, currency_data):
    """
    Post a currency record to the central API.
    Returns (status_code, response_data)
    """
    endpoint = "/api/currency-master/currencies/"
    currency_data["client_id"] = client_id
    res = _request("POST", endpoint, json=currency_data)
    try:
        data = res.json()
    except ValueError:
        data = {}
    return res.status_code, data


def put_currency_to_central(client_id, currency_id, currency_data):
    """
    Update a currency record in the central API.
    """
    endpoint = "/api/currency-master/currencies/"
    currency_data["client_id"] = client_id
    currency_data["id"] = currency_id
    res = _request("PUT", endpoint, json=currency_data)
    try:
        data = res.json()
    except ValueError:
        data = {}
    return res.status_code, data


def delete_currency_from_central(currency_id):
    """
    Delete a currency record from the central API.
    Returns status_code (should be 204)
    """
    endpoint = f"/api/currency-master/currencies/{currency_id}/"
    res = _request("DELETE", endpoint)
    return res.status_code


# ========== User Master Integration (Company Users) ==========

def post_user_to_central(client_id, user_data):
    """
    Post a company user to the central API's user-master endpoint.
    This creates a user record that can be used for central login.
    
    Required fields in user_data:
    - first_name, last_name, username, email, phone_number
    - password (for new users)
    - user_role (ADMIN or USER)
    - At least one product access flag must be true (claudius, trellisco, etc.)
    
    Returns (status_code, response_data)
    """
    import sys
    endpoint = "/api/user-master/"
    user_data["client_id"] = client_id
    
    print(f"[POST_USER] Sending POST to {endpoint}", file=sys.stderr)
    print(f"[POST_USER] URL: {settings.CENTRAL_BASE_URL.rstrip('/')}{endpoint}", file=sys.stderr)
    print(f"[POST_USER] Payload keys: {list(user_data.keys())}", file=sys.stderr)
    
    res = _request("POST", endpoint, json=user_data)
    
    print(f"[POST_USER] Response status: {res.status_code}", file=sys.stderr)
    
    try:
        data = res.json()
        print(f"[POST_USER] Response data: {data}", file=sys.stderr)
    except ValueError:
        data = {}
        print(f"[POST_USER] Failed to parse JSON response", file=sys.stderr)
    
    return res.status_code, data


def put_user_to_central(client_id, user_id, user_data):
    """
    Update a company user in the central API.
    """
    endpoint = f"/api/user-master/{user_id}/"
    user_data["client_id"] = client_id
    res = _request("PUT", endpoint, json=user_data)
    try:
        data = res.json()
    except ValueError:
        data = {}
    return res.status_code, data


def patch_user_to_central(user_id, user_data):
    """
    Partially update a company user in the central API.
    Useful for updating just specific fields.
    """
    endpoint = f"/api/user-master/{user_id}/"
    res = _request("PATCH", endpoint, json=user_data)
    try:
        data = res.json()
    except ValueError:
        data = {}
    return res.status_code, data


def delete_user_from_central(user_id):
    """
    Delete a company user from the central API.
    Returns status_code (should be 204)
    """
    endpoint = f"/api/user-master/{user_id}/"
    res = _request("DELETE", endpoint)
    return res.status_code