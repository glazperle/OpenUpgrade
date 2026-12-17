from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestL10nVnEdiViettelMigration(TransactionCase):
    def _moves(self):
        self.env.cr.execute(
            "SELECT value FROM ir_config_parameter "
            "WHERE key = 'ou20.l10n_vn_edi_viettel.moves'"
        )
        row = self.env.cr.fetchone()
        self.assertTrue(row, "test data missing")
        return self.env["account.move"].browse(int(i) for i in row[0].split(","))

    def test_symbol_per_company(self):
        """The symbol keeps its template code and belongs to the invoice company"""
        vn_move, _cancelled, other_move = self._moves()
        symbol = vn_move.l10n_vn_edi_invoice_symbol
        self.assertEqual(symbol.name, "K26TOU")
        self.assertEqual(symbol.invoice_template_code, "1/OU20")
        self.assertEqual(symbol.company_id, vn_move.company_id)
        other_symbol = other_move.l10n_vn_edi_invoice_symbol
        self.assertEqual(other_symbol.name, "K26TOU")
        self.assertEqual(other_symbol.invoice_template_code, "1/OU20")
        self.assertEqual(other_symbol.company_id, other_move.company_id)
        self.assertNotEqual(other_symbol, symbol)

    def test_company_default_symbol(self):
        """A customer default does not become the company default"""
        vn_move = self._moves()[0]
        self.assertFalse(vn_move.company_id.l10n_vn_edi_symbol_id)

    def test_cancelled_state(self):
        """The dropped state 'canceled' becomes empty"""
        cancelled = self._moves()[1]
        self.assertFalse(cancelled.l10n_vn_edi_invoice_state)
        self.assertFalse(cancelled.l10n_vn_edi_invoice_transaction_id)
        self.assertFalse(cancelled.l10n_vn_edi_invoice_number)
