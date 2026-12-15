from types import SimpleNamespace
from unittest.mock import Mock, patch

from django.test import TestCase

from apps.accounts.models import Company
from .models import Tax
from .sync_to_central import sync_tax_to_central
from .views import TaxViewSet


class TaxCountryRoutingTests(TestCase):
    def setUp(self):
        self.company = Company.objects.create(
            client_id="CLIENT-A",
            country="Canada",
        )
        self.tax = SimpleNamespace(
            client_id="CLIENT-A",
            code="VAT20",
            name="VAT 20%",
            cal_method="PERCENTAGE",
            status="ACTIVE",
            central_id=None,
            save=Mock(),
            delete=Mock(),
        )
        self.view = TaxViewSet()
        self.view.request = SimpleNamespace(
            user=SimpleNamespace(client_id="CLIENT-A")
        )

    @patch(
        "apps.masters.views.sync_tax_to_central",
        return_value=(True, "Tax synced", 42),
    )
    @patch("apps.masters.views.delete_tax_from_central_db", return_value=(True, ""))
    def test_non_india_company_uses_other_api_for_tax_crud(
        self, _delete_tax, sync_tax
    ):
        serializer = Mock()
        serializer.save.return_value = self.tax

        with patch("builtins.print"):
            self.view.perform_create(serializer)
            self.view.perform_update(serializer)
            self.tax.central_id = 42
            self.view.perform_destroy(self.tax)

        self.assertEqual(sync_tax.call_count, 2)
        self.assertTrue(
            all(call.kwargs["tax_type"] == "other" for call in sync_tax.call_args_list)
        )
        self.assertEqual(
            [call.kwargs["country"] for call in serializer.save.call_args_list],
            ["Canada", "Canada"],
        )
        _delete_tax.assert_called_once_with(self.tax, tax_type="other")

    @patch(
        "apps.masters.views.sync_tax_to_central",
        return_value=(True, "Tax synced", 42),
    )
    def test_india_company_keeps_using_india_api(self, sync_tax):
        self.company.country = "  iNdIa "
        self.company.save(update_fields=["country"])

        serializer = Mock()
        serializer.save.return_value = self.tax
        with patch("builtins.print"):
            self.view.perform_create(serializer)

        sync_tax.assert_called_once_with(self.tax, tax_type="india")

    @patch(
        "apps.masters.sync_to_central.post_tax_to_central",
        return_value=(201, {"id": 42}),
    )
    def test_other_tax_sync_persists_central_id(self, post_tax):
        success, _message, central_id = sync_tax_to_central(
            self.tax, tax_type="other"
        )

        self.assertTrue(success)
        self.assertEqual(central_id, 42)
        self.assertEqual(self.tax.central_id, 42)
        post_tax.assert_called_once()

    def test_tax_country_defaults_to_non_null_value(self):
        tax = Tax.objects.create(
            client_id="CLIENT-A",
            code="VAT5",
            name="VAT 5%",
        )

        self.assertEqual(tax.country, "")
