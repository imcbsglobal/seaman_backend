from unittest.mock import patch
from types import SimpleNamespace

from django.test import TestCase
from rest_framework.test import APIRequestFactory, force_authenticate

from .central import fetch_financial_years, put_tax_to_central
from .models import FinancialYearSetup, UserPermission
from .sync import sync_from_central
from .views import UserPermissionsView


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
        return_value={
            "company_name": "Example",
            "country": "INDIA",
            "currency_symbol": "₹",
        },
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
        self.assertEqual(company.currency_symbol, "₹")


class TaxMasterApiTests(TestCase):
    @patch("apps.accounts.central._request")
    def test_put_uses_collection_endpoint_and_record_id_in_body(self, request):
        request.return_value.json.return_value = {"id": 42}
        tax_data = {"code": "VAT20", "name": "VAT 20%"}

        status_code, response = put_tax_to_central(
            "CLIENT-A", 42, tax_data, tax_type="other"
        )

        self.assertEqual(status_code, request.return_value.status_code)
        self.assertEqual(response, {"id": 42})
        request.assert_called_once_with(
            "PUT",
            "/api/tax-master/other/",
            json={
                "code": "VAT20",
                "name": "VAT 20%",
                "client_id": "CLIENT-A",
                "id": 42,
            },
        )


class UserPermissionsApiTests(TestCase):
    def setUp(self):
        self.factory = APIRequestFactory()
        UserPermission.objects.create(
            client_id="CLIENT-A",
            username="demo",
            menu="master.customer",
            allowed=False,
        )

    def request_permissions(self, username, role="user", token_username="demo"):
        request = self.factory.get(f"/user-control/permissions/{username}/")
        force_authenticate(
            request,
            user=SimpleNamespace(
                is_authenticated=True,
                pk=1,
                id=1,
                client_id="CLIENT-A",
                username=token_username,
                role=role,
            ),
        )
        return UserPermissionsView.as_view()(request, username=username)

    def test_user_can_read_own_permissions(self):
        response = self.request_permissions("demo")

        self.assertEqual(response.status_code, 200)
        permission = next(p for p in response.data if p["menu"] == "master.customer")
        self.assertFalse(permission["allowed"])

    def test_user_cannot_read_another_users_permissions(self):
        response = self.request_permissions("other")

        self.assertEqual(response.status_code, 403)

    def test_admin_can_read_other_users_permissions(self):
        response = self.request_permissions("demo", role="admin", token_username="admin")

        self.assertEqual(response.status_code, 200)

    def test_user_cannot_update_permissions(self):
        request = self.factory.patch(
            "/user-control/permissions/demo/",
            {"permissions": {"master.customer": True}},
            format="json",
        )
        force_authenticate(
            request,
            user=SimpleNamespace(
                is_authenticated=True,
                pk=1,
                id=1,
                client_id="CLIENT-A",
                username="demo",
                role="user",
            ),
        )

        response = UserPermissionsView.as_view()(request, username="demo")

        self.assertEqual(response.status_code, 403)
