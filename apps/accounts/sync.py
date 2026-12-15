from django.db import transaction
from django.utils import timezone

from .central import fetch_company, fetch_financial_years, fetch_user
from .models import Company, ClientUser, FinancialYearSetup

COMPANY_FIELDS = [
    "email", "phone_number", "gst_number", "pan_number",
    "address_line_1", "address_line_2", "city", "district", "state", "country",
]


def sync_from_central(client_id, username):
    """Pull company, user and financial-year records from central - parallelized for speed."""
    from concurrent.futures import ThreadPoolExecutor
    
    # Parallelize the three fetch calls
    def get_company():
        try:
            return fetch_company(client_id)
        except Exception:
            return None
    
    def get_user():
        try:
            return fetch_user(client_id, username)
        except Exception:
            return None
    
    def get_years():
        try:
            return fetch_financial_years(client_id)
        except Exception:
            return []
    
    # Execute all three fetches in parallel
    with ThreadPoolExecutor(max_workers=3) as executor:
        company_future = executor.submit(get_company)
        user_future = executor.submit(get_user)
        years_future = executor.submit(get_years)
        
        company = company_future.result(timeout=20)
        cuser = user_future.result(timeout=20)
        years = years_future.result(timeout=20)
    
    year = next((y for y in years if str(y.get("status", "")).upper() == "OPEN"), None)

    client_defaults = {"synced_at": timezone.now()}
    if company:
        client_defaults["company"] = company.get("company_name") or ""
        # Only update logo_url if central provides one (preserve local logo if central returns empty)
        if company.get("logo_url"):
            client_defaults["logo_url"] = company.get("logo_url")
        for field in COMPANY_FIELDS:
            client_defaults[field] = company.get(field) or ""
        currency_symbol = company.get("currency_symbol", company.get("currencySymbol"))
        if currency_symbol is not None:
            client_defaults["currency_symbol"] = currency_symbol or ""
    if year:
        client_defaults.update(
            country_code=year.get("country_code") or "",
            currency_code=year.get("currency_code") or "",
            fy_code=year.get("fy_code") or "",
            fy_from_date=year.get("from_date"),
            fy_to_date=year.get("to_date"),
            fy_status=year.get("status") or "",
        )

    user_defaults = {"is_active": True}
    if cuser:
        user_defaults.update(
            first_name=cuser.get("first_name") or "",
            last_name=cuser.get("last_name") or "",
            email=cuser.get("email") or "",
            phone_number=cuser.get("phone_number") or "",
            user_role=(cuser.get("user_role") or "USER").upper(),
            central_id=cuser.get("id"),
            is_active=str(cuser.get("status", "ACTIVE")).upper() == "ACTIVE",
        )

    with transaction.atomic():
        company, _ = Company.objects.update_or_create(client_id=client_id, defaults=client_defaults)
        user, _ = ClientUser.objects.update_or_create(
            client_id=client_id, username=username, defaults=user_defaults
        )
        for financial_year in years:
            FinancialYearSetup.objects.update_or_create(
                client_id=client_id,
                fy_code=financial_year["fy_code"],
                defaults={
                    "f_from_date": financial_year["from_date"],
                    "f_to_date": financial_year["to_date"],
                    "status": str(financial_year["status"]).upper(),
                },
            )
    return company, user