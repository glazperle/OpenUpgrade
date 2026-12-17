from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestL10nArWithholdingMigration(TransactionCase):
    def test_withholding_taxes(self):
        """
        v19 withholding taxes of vendor and customer payments are withholding
        taxes of purchases and sales with a negative amount
        """
        taxes = self.env["account.tax"].search(
            [("name", "in", ("OU20 AR supplier", "OU20 AR customer"))]
        )
        self.assertEqual(len(taxes), 2, "test data missing")
        expected = {"OU20 AR supplier": "purchase", "OU20 AR customer": "sale"}
        for tax in taxes:
            self.assertEqual(tax.type_tax_use, expected[tax.name], tax.name)
            self.assertTrue(tax.is_withholding_tax, tax.name)
            self.assertEqual(tax.amount, -2, tax.name)
            self.assertEqual(tax.l10n_ar_withholding_tax_type, "earnings", tax.name)
            self.assertEqual(tax.withholding_sequence_id.name, "OU20 AR withholding")

    def test_tax_base_account(self):
        """The tax base account of the companies is the generic one"""
        company = self.env["res.company"].search([("name", "=", "OU20 AR company")])
        self.env.cr.execute(
            "SELECT l10n_ar_tax_base_account_id FROM res_company WHERE id = %s",
            (company.id,),
        )
        v19_account = self.env.cr.fetchone()[0]
        self.assertTrue(v19_account, "test data missing")
        self.assertEqual(company.withholding_tax_base_account_id.id, v19_account)

    def _payments(self):
        self.env.cr.execute(
            "SELECT value FROM ir_config_parameter "
            "WHERE key = 'ou20.l10n_ar_withholding.payments'"
        )
        return [
            (self.env["account.payment"].browse(int(pid)), int(count))
            for pid, count in (
                item.split(":") for item in self.env.cr.fetchone()[0].split(",")
            )
        ]

    def test_payment_withholding_lines(self):
        """
        The withholdings of a posted v19 payment are its withholding lines, in
        the payment currency; its journal items stay as they are
        """
        for payment, line_count in self._payments()[:2]:
            name = payment.currency_id.name
            self.assertEqual(payment.withhold, "withhold_pay", name)
            line = payment.withholding_line_ids
            self.assertEqual(len(line), 1, name)
            self.assertEqual(
                line.tax_id,
                self.env.ref(
                    f"account.{payment.company_id.id}"
                    "_ex_tax_withholding_iibb_caba_applied"
                ),
                name,
            )
            self.assertTrue(line.name, name)
            self.assertEqual(line.base_amount, 1000.0, name)
            self.assertEqual(line.amount, 100.0, name)
            self.assertEqual(
                line.account_id,
                payment.company_id.withholding_tax_base_account_id,
                name,
            )
            self.assertEqual(len(payment.move_id.line_ids), line_count, name)
        self.assertEqual(self._payments()[1][0].currency_id.name, "USD")

    def test_draft_payment(self):
        """A payment reset to draft gets no withholding lines"""
        payment, _line_count = self._payments()[2]
        self.assertEqual(payment.state, "draft")
        self.assertFalse(payment.withholding_line_ids)
        self.assertEqual(payment.withhold, "payment")
