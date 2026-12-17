from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestPaymentCustomMigration(TransactionCase):
    def test_redirect_form(self):
        """
        Test that the providers on the removed v19 redirect form use the generic
        redirect form of v20
        """
        stored = self.env["ir.config_parameter"].get_str(
            "openupgrade_test_payment_custom.provider_ids"
        )
        # the transfer provider of the payment_custom data used the v19 form
        self.assertTrue(stored, "test data of the redirect form missing")
        generic = self.env.ref("payment.generic_redirect_form")
        providers = self.env["payment.provider"].browse(
            int(x) for x in stored.split(",")
        )
        for provider in providers:
            self.assertEqual(provider.redirect_form_view_id, generic)

    def test_wire_transfer_per_provider(self):
        """
        Test that the wire transfer method exists once per transfer provider
        and that its xmlid stays on the method of the data provider
        """
        transfer = self.env.ref("payment.payment_provider_transfer")
        method = self.env.ref("payment_custom.payment_method_wire_transfer")
        self.assertEqual(method.provider_id, transfer)
        providers = (
            self.env["payment.provider"]
            .with_context(active_test=False)
            .search([("custom_mode", "=", "wire_transfer")])
        )
        for provider in providers:
            self.assertEqual(
                self.env["payment.method"]
                .with_context(active_test=False)
                .search_count(
                    [("provider_id", "=", provider.id), ("code", "=", "wire_transfer")]
                ),
                1,
                provider.name,
            )


@openupgrade_test
class TestPaymentCustomMigrationOffer(TransactionCase):
    """What the portal offers once all modules are loaded (post_install)"""

    test_tags = {"openupgrade", "post_install"}

    def test_offered_methods_unchanged(self):
        """
        Test that the portal offers for an invoice what v19 offered: an
        enabled provider with an active method keeps offering it, a provider
        in use whose method was inactive in v19 still offers nothing, and
        the method of disabled providers stays off. The transfer provider of
        the module data stays in test mode
        """
        if "account.move" not in self.env:
            self.skipTest("account is not installed")
        stored = self.env["ir.config_parameter"].get_str(
            "openupgrade_test_payment_custom.enabled_ids"
        )
        self.assertTrue(stored, "test data of the enabled providers missing")
        transfer_id, second_id, invoice_id, user_id, offered_id = (
            int(x) for x in stored.split(",")
        )
        Provider = self.env["payment.provider"]
        transfer = Provider.browse(transfer_id)
        second = Provider.browse(second_id)
        offered = Provider.browse(offered_id)
        invoice = self.env["account.move"].browse(invoice_id)
        self.assertEqual(
            (transfer.active, transfer.is_live, transfer.is_published),
            (True, False, True),
        )
        self.assertEqual((second.active, second.is_live), (True, True))
        self.assertEqual(
            (offered.active, offered.is_live, offered.is_published), (True, True, True)
        )
        Method = self.env["payment.method"].with_context(active_test=False)
        for provider in transfer | second:
            method = Method.search(
                [("provider_id", "=", provider.id), ("code", "=", "wire_transfer")]
            )
            self.assertEqual(len(method), 1, provider.name)
            self.assertFalse(method.active, provider.name)
        wire_transfer = self.env.ref("payment_custom.payment_method_wire_transfer")
        self.assertEqual(wire_transfer.provider_id, transfer)
        offered_method = Method.search([("code", "=", "ou20transfer")])
        self.assertEqual(offered_method.provider_id, offered)
        self.assertTrue(offered_method.active)
        # as the portal does for a customer
        portal_user = self.env["res.users"].browse(user_id)
        providers = (
            Provider.with_user(portal_user)
            .sudo()
            ._find_available_providers(
                invoice.company_id.id,
                invoice.partner_id.id,
                invoice.amount_residual,
                currency_id=invoice.currency_id.id,
                invoice_id=invoice.id,
            )
        )
        self.assertIn(offered, providers)
        self.assertIn(transfer, providers)
        methods = providers._find_available_payment_methods(
            invoice.partner_id.id, currency_id=invoice.currency_id.id
        )
        self.assertIn(offered_method, methods)
        self.assertFalse(methods.filtered(lambda m: m.provider_id == transfer))
        # an active v19 method of a provider that is archived now is archived too
        # (other test data may enable the cash on delivery provider)
        self.assertFalse(
            Method.search_count(
                [
                    ("code", "=", "cash_on_delivery"),
                    ("active", "=", True),
                    ("provider_id.active", "=", False),
                ]
            )
        )
