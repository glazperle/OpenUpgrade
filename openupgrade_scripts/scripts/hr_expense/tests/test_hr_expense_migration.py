from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestHrExpenseMigration(TransactionCase):
    def test_noupdate_changes(self):
        """Test that the changed noupdate records are loaded"""
        self.assertEqual(
            self.env.ref("hr_expense.mail_act_expense_approval").icon, "attach_money"
        )

    def test_obsolete_sequence(self):
        """Test that the unused expense sequence is deleted"""
        self.assertFalse(
            self.env.ref("hr_expense.seq_hr_expense_invoice", raise_if_not_found=False)
        )
        self.assertFalse(
            self.env["ir.sequence"].search([("code", "=", "hr.expense.invoice")])
        )
