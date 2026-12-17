from odoo import fields
from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestL10nEsEdiVerifactuMigration(TransactionCase):
    def _move(self, ref):
        move = self.env["account.move"].search([("ref", "=", ref)])
        self.assertTrue(move, f"test data missing: {ref}")
        return move

    def test_refund_reason_and_regime(self):
        """Refund reason and regime key of v19 are the fields of l10n_es"""
        self.assertEqual(
            self._move("OU20 ES Veri*Factu refund").l10n_es_invoice_type, "R3"
        )
        self.assertEqual(
            self._move("OU20 ES Veri*Factu export").l10n_es_regime_code, "02_sale"
        )

    def test_issuer(self):
        """
        The document of v19 is issued by the company, whose chain continues in
        the issuer of the company
        """
        export = self._move("OU20 ES Veri*Factu export")
        company = export.company_id
        document = self.env["l10n_es_edi_verifactu.document"].search(
            [("move_id", "=", export.id)]
        )
        self.assertEqual(document.obligado_partner_id, company.partner_id)
        issuer = self.env["l10n_es_edi_verifactu.issuer"].search(
            [
                ("company_id", "=", company.id),
                ("obligado_partner_id", "=", company.partner_id.id),
            ]
        )
        self.assertEqual(issuer.chain_sequence_id.name, "OU20 Veri*Factu chain")
        self.assertEqual(
            issuer.next_batch_time, fields.Datetime.to_datetime("2026-11-02 10:00:00")
        )
        self.assertEqual(issuer._get_last_document(), document)
