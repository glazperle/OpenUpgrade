from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestL10nAccountWithholdingTaxMigration(TransactionCase):
    def test_withholding_tax(self):
        """The withholding flag of v19 is is_withholding_tax"""
        tax = self.env["account.tax"].search([("name", "=", "OU20 withholding")])
        self.assertTrue(tax, "test data missing")
        self.assertTrue(tax.is_withholding_tax)

    def test_payment_withhold(self):
        """Payments that withheld taxes withhold and pay, the others only pay"""
        payments = self.env["account.payment"].search(
            [("memo", "in", ("OU20 withheld", "OU20 not withheld"))]
        )
        self.assertEqual(len(payments), 2, "test data missing")
        self.assertEqual(
            {p.memo: p.withhold for p in payments},
            {"OU20 withheld": "withhold_pay", "OU20 not withheld": "payment"},
        )
