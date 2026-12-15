from types import SimpleNamespace

from django.test import SimpleTestCase

from .views import quotation_currency


class QuotationCurrencyTests(SimpleTestCase):
    def test_uses_company_currency_code(self):
        company = SimpleNamespace(
            currency_code="AED",
            currency_symbol="د.إ",
            country_code="AE",
            country="UAE",
        )

        self.assertEqual(
            quotation_currency(company),
            {
                "currency_code": "AED",
                "currency_symbol": "د.إ",
                "currency_name": "AED",
            },
        )

    def test_does_not_infer_currency_from_country(self):
        company = SimpleNamespace(currency_code="AED", currency_symbol="")

        self.assertEqual(quotation_currency(company)["currency_symbol"], "AED")

    def test_uses_currency_code_when_company_symbol_is_missing(self):
        company = SimpleNamespace(currency_code="", country_code="AE", country="UAE")

        self.assertEqual(quotation_currency(company)["currency_code"], "")
        self.assertEqual(quotation_currency(company)["currency_symbol"], "")
        self.assertEqual(quotation_currency(None)["currency_name"], "")
