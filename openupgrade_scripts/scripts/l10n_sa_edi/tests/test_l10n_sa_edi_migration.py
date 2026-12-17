from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestL10nSaEdiMigration(TransactionCase):
    def _param(self, key):
        self.env.cr.execute(
            "SELECT value FROM ir_config_parameter WHERE key = %s", (key,)
        )
        row = self.env.cr.fetchone()
        return row and row[0]

    def test_identification(self):
        """The additional identification is the identifier SA_<scheme>"""
        partner = self.env["res.partner"].search([("name", "=", "OU20 SA partner")])
        self.assertTrue(partner, "test data missing")
        self.assertEqual(partner.additional_identifiers, {"SA_CRN": "1010010000"})
        self.assertEqual(partner.l10n_sa_edi_additional_identification_scheme, "CRN")

    def test_exemption_reason(self):
        """The ZATCA exemption reason is the UBL exemption reason"""
        tax = self.env["account.tax"].browse(int(self._param("ou20.l10n_sa_edi.tax")))
        self.assertEqual(tax.ubl_cii_tax_exemption_reason_code, "VATEX-SA-32")

    def test_documents(self):
        """Posted invoices sent in v19 have a ZATCA document"""
        ids = self._param("ou20.l10n_sa_edi.moves")
        self.assertTrue(ids, "test data missing")
        accepted, timeout = self.env["account.move"].browse(
            int(i) for i in ids.split(",")
        )
        self.assertEqual(accepted.l10n_sa_edi_state, "accepted")
        self.assertEqual(accepted.l10n_sa_chain_index, 7)
        self.assertEqual(
            accepted.l10n_sa_edi_document_id.attachment_id.name, "OU20_zatca.xml"
        )
        # no stored XML to resend: submitted again with a new chain index
        self.assertEqual(timeout.l10n_sa_edi_state, "to_send")
        self.assertFalse(timeout.l10n_sa_chain_index)
        self.assertEqual(len(accepted.l10n_sa_edi_log_ids), 1)
        self.assertEqual(
            accepted.l10n_sa_is_test, accepted.company_id.l10n_sa_api_mode != "prod"
        )
