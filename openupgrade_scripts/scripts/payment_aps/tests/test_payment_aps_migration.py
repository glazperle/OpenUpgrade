from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestPaymentApsMigration(TransactionCase):
    """Once all modules are loaded, the end-migration of payment included"""

    test_tags = {"openupgrade", "post_install"}

    def setUp(self):
        super().setUp()
        stored = self.env["ir.config_parameter"].get_str(
            "openupgrade_test_payment_aps.ids"
        )
        self.assertTrue(stored, "test data missing")
        provider_id, twin_id, self.tx_id = (int(x) for x in stored.split(","))
        Provider = self.env["payment.provider"].with_context(active_test=False)
        self.provider = Provider.browse(provider_id)
        self.twin = Provider.browse(twin_id)
        self.providers = self.provider | self.twin

    def _methods(self, provider):
        return {
            method.code: method
            for method in provider.with_context(active_test=False).payment_method_ids
        }

    def test_methods_of_module_data(self):
        """
        Test that the methods of the module data belong to the provider of the
        module data, and that the brands of both providers are their own
        """
        xmlids = self.env["ir.model.data"].search(
            [("module", "=", "payment_aps"), ("model", "=", "payment.method")]
        )
        self.assertTrue(xmlids)
        methods = self.env["payment.method"].browse(xmlids.mapped("res_id"))
        self.assertEqual(methods.provider_id, self.provider)
        for provider in self.providers:
            for method in self._methods(provider).values():
                if method.primary_payment_method_id:
                    self.assertEqual(
                        method.primary_payment_method_id.provider_id, provider
                    )

    def test_copy_follows_module_data(self):
        """
        Test that the copy of the provider has the methods of the module data,
        with the same structure and support, and the same form views
        """
        twin = self._methods(self.twin)
        for code, method in self._methods(self.provider).items():
            if code == "card":
                continue  # kept for its transaction
            self.assertIn(code, twin)
            for field in (
                "support_tokenization",
                "support_manual_capture",
                "support_refund",
                "supported_country_ids",
                "supported_currency_ids",
            ):
                self.assertEqual(twin[code][field], method[field], f"{code} {field}")
            self.assertEqual(
                twin[code].primary_payment_method_id.code,
                method.primary_payment_method_id.code,
                code,
            )
        for field in ("redirect_form_view_id", "inline_form_view_id"):
            self.assertEqual(self.twin[field], self.provider[field], field)
        # the v19 redirect form of the module is gone
        self.assertEqual(
            self.provider.redirect_form_view_id,
            self.env.ref("payment.generic_redirect_form"),
        )
        self.assertFalse(self.env.ref("payment_aps.redirect_form", False))

    def test_dropped_methods(self):
        """
        Test that methods v20 dropped for the provider are deleted, unless a
        transaction refers to them: then they are archived
        """
        tx = self.env["payment.transaction"].browse(self.tx_id)
        self.assertEqual(tx.payment_method_id.code, "card")
        self.assertEqual(tx.payment_method_id.provider_id, self.provider)
        self.assertFalse(tx.payment_method_id.active)
        self.assertNotIn("card", self._methods(self.twin))
        for provider in self.providers:
            self.assertNotIn("argencard", self._methods(provider))

    def test_method_data(self):
        """Test that the methods follow the v20 module data on both providers"""
        countries = self.env["res.country"]
        for xmlid in ("base.kw",):
            countries |= self.env.ref(xmlid)
        for provider in self.providers:
            methods = self._methods(provider)
            self.assertEqual(methods["knet"].supported_country_ids, countries)
            self.assertFalse(methods["amex"].primary_payment_method_id, "amex")
            self.assertFalse(
                methods["mastercard"].primary_payment_method_id, "mastercard"
            )
            self.assertFalse(methods["meeza"].primary_payment_method_id, "meeza")
            self.assertFalse(methods["naps"].primary_payment_method_id, "naps")
            self.assertFalse(methods["omannet"].primary_payment_method_id, "omannet")
            self.assertFalse(methods["visa"].primary_payment_method_id, "visa")

    def test_card_brands_primary(self):
        """
        Test that VISA, a card brand offered in v19, is a primary method offered
        by both providers, and that card is no method of APS anymore
        """
        for provider in self.providers:
            visa = self._methods(provider)["visa"]
            self.assertFalse(visa.primary_payment_method_id)
            self.assertTrue(visa.active)
        self.assertFalse(self._methods(self.provider)["card"].active)
