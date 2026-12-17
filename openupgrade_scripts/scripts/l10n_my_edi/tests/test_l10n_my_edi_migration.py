from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestL10nMyEdiMigration(TransactionCase):
    def test_document_journal_and_type(self):
        """MyInvois documents get the journal and type of their invoice"""
        self.env.cr.execute(
            "SELECT value FROM ir_config_parameter "
            "WHERE key = 'ou20.l10n_my_edi.documents'"
        )
        row = self.env.cr.fetchone()
        self.assertTrue(row, "test data missing")
        linked_id, alone_id, invoice_id = (int(i) for i in row[0].split(","))
        linked, alone = self.env["myinvois.document"].browse([linked_id, alone_id])
        invoice = self.env["account.move"].browse(invoice_id)
        self.assertEqual(linked.journal_id, invoice.journal_id)
        self.assertEqual(linked.move_type, "out_refund")
        self.assertFalse(linked.is_consolidated_invoice)
        self.assertEqual(alone.journal_id.type, "sale")
        self.assertEqual(alone.journal_id.company_id, alone.company_id)
        self.assertEqual(alone.move_type, "out_invoice")
