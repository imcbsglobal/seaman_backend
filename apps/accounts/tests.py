from unittest.mock import patch

from django.test import TestCase

from .central import fetch_financial_years
from .models import FinancialYearSetup
from .sync import sync_from_central


class FinancialYearSyncTests(TestCase):
    def test_fetch_financial_years_filters_by_client_id(self):
        central_years = [
            {"client_id": "CLIENT-A", "fy_code": "FY-2026-2027"},
            {"client_id": "CLIENT-B", "fy_code": "FY-2026"},
        ]
        with patch("apps.accounts.central._get_list", return_value=central_years) as get_list:
            years = fetch_financial_years("client-a")

        get_list.assert_called_once_with(
            "/api/financial-year/customer-wise/", {"client_id": "client-a"}
        )
        self.assertEqual([year["fy_code"] for year in years], ["FY-2026-2027"])

    @patch("apps.accounts.sync.fetch_user", return_value=None)
    @patch(
        "apps.accounts.sync.fetch_company",
        return_value={"company_name": "Example", "country": "INDIA"},
    )
    @patch(
        "apps.accounts.sync.fetch_financial_years",
        return_value=[
            {
                "fy_code": "FY-2026-2027",
                "from_date": "2026-04-01",
                "to_date": "2027-03-31",
                "status": "CLOSED",
            },
            {
                "fy_code": "FY-2027-2028",
                "from_date": "2027-04-01",
                "to_date": "2028-03-31",
                "status": "OPEN",
                "country_code": "IN",
                "currency_code": "INR",
            },
        ],
    )
    def test_sync_saves_all_years_and_sets_company_open_year(self, *_mocks):
        company, _ = sync_from_central("CLIENT-A", "admin")

        self.assertEqual(
            list(
                FinancialYearSetup.objects.filter(client_id="CLIENT-A")
                .order_by("f_from_date")
                .values_list("fy_code", "status")
            ),
            [("FY-2026-2027", "CLOSED"), ("FY-2027-2028", "OPEN")],
        )
        self.assertEqual(company.fy_code, "FY-2027-2028")
