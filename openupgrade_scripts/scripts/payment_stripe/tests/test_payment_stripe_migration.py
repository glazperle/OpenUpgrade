from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestPaymentStripeMigration(TransactionCase):
    """Once all modules are loaded, the end-migration of payment included"""

    test_tags = {"openupgrade", "post_install"}

    def setUp(self):
        super().setUp()
        stored = self.env["ir.config_parameter"].get_str(
            "openupgrade_test_payment_stripe.ids"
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
            [("module", "=", "payment_stripe"), ("model", "=", "payment.method")]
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
            if code == "sofort":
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

    def test_dropped_methods(self):
        """
        Test that methods v20 dropped for the provider are deleted, unless a
        transaction refers to them: then they are archived
        """
        tx = self.env["payment.transaction"].browse(self.tx_id)
        self.assertEqual(tx.payment_method_id.code, "sofort")
        self.assertEqual(tx.payment_method_id.provider_id, self.provider)
        self.assertFalse(tx.payment_method_id.active)
        self.assertNotIn("sofort", self._methods(self.twin))
        for provider in self.providers:
            self.assertNotIn("argencard", self._methods(provider))

    def test_method_data(self):
        """Test that the methods follow the v20 module data on both providers"""
        countries = self.env["res.country"]
        for xmlid in ("base.au",):
            countries |= self.env.ref(xmlid)
        for provider in self.providers:
            methods = self._methods(provider)
            self.assertEqual(
                methods["becs_direct_debit"].supported_country_ids, countries
            )

    def test_wero(self):
        """
        Test that the v19 Wero method is the Wero brand of v20, once per
        provider
        """
        wero = self.env.ref("payment_stripe.payment_method_wero_brand")
        self.assertEqual(wero.code, "wero")
        self.assertEqual(wero.provider_id, self.provider)
        self.assertEqual(wero.primary_payment_method_id.code, "ideal")
        for provider in self.providers:
            methods = provider.with_context(active_test=False).payment_method_ids
            self.assertEqual(len(methods.filtered(lambda m: m.code == "wero")), 1)

    def test_method_of_copy_only(self):
        """
        Test that the provider gets its own record of a method only its copy
        served in v19, inactive and under the xmlid of the module data, and that
        the copy keeps its record
        """
        bancontact = self.env.ref("payment_stripe.payment_method_bancontact")
        self.assertEqual(bancontact.provider_id, self.provider)
        self.assertFalse(bancontact.active)
        self.assertIn("bancontact", self._methods(self.twin))
