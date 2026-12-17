from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestL10nEsEdiSiiMigration(TransactionCase):
    def _move(self, ref):
        move = self.env["account.move"].search([("ref", "=", ref)])
        self.assertTrue(move, f"test data missing: {ref}")
        return move

    def test_sii_documents(self):
        """Sent invoices keep their CSV and are not to send again"""
        sent = self._move("OU20 ES SII sent")
        self.assertEqual(sent.l10n_es_edi_sii_document_ids.state, "accepted")
        self.assertEqual(sent.l10n_es_edi_csv, "OU20CSV1")
        to_cancel = self._move("OU20 ES SII to cancel")
        self.assertEqual(to_cancel.l10n_es_edi_sii_document_ids.state, "to_cancel")
        self.assertEqual(to_cancel.l10n_es_edi_csv, "OU20CSV2")
        if sent.l10n_es_edi_is_required:
            self.assertEqual(sent.l10n_es_edi_sii_state, "sent")
        # sent again as a modification of the registered invoice
        modified = self._move("OU20 ES SII modified")
        self.assertEqual(modified.l10n_es_edi_sii_document_ids.state, "to_send")
        self.assertTrue(modified._l10n_es_sii_has_registration_csv())

    def test_edi_documents_dropped(self):
        """
        No EDI document of the obsolete SII format is left, so Odoo can delete
        the format
        """
        self.env.cr.execute(
            """
            SELECT count(*) FROM account_edi_document edi
            JOIN ir_model_data imd ON imd.res_id = edi.edi_format_id
            WHERE imd.module = 'l10n_es_edi_sii' AND imd.name = 'edi_es_sii'
            """
        )
        self.assertEqual(self.env.cr.fetchone()[0], 0)
