from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestL10nEgEdiEtaMigration(TransactionCase):
    def _param(self, key):
        self.env.cr.execute(
            "SELECT value FROM ir_config_parameter WHERE key = %s", (key,)
        )
        row = self.env.cr.fetchone()
        return row and row[0]

    def test_submission(self):
        """The ETA answer of v19 is a submission, the invoice counts as accepted"""
        move_id = self._param("ou20.l10n_eg_edi_eta.move")
        self.assertTrue(move_id, "test data missing")
        move = self.env["account.move"].browse(int(move_id))
        submission = move.l10n_eg_eta_submission_ids
        self.assertEqual(len(submission), 1)
        self.assertEqual(submission.eta_document_uuid, "OU20UUID")
        self.assertEqual(submission.eta_document_longid, "OU20LONGID")
        self.assertEqual(submission.eta_submission_id, "OU20SUBMISSION")
        self.assertEqual(submission.state, "accepted")
        self.assertEqual(move.l10n_eg_edi_submission_state, "accepted")
        self.assertEqual(move.l10n_eg_uuid, "OU20UUID")

    def test_invalid_submission(self):
        """An invoice ETA found invalid is rejected and can be corrected"""
        move = self.env["account.move"].browse(
            int(self._param("ou20.l10n_eg_edi_eta.invalid"))
        )
        self.assertEqual(move.l10n_eg_eta_submission_ids.state, "rejected")
        self.assertEqual(move.l10n_eg_edi_submission_state, "rejected")

    def test_company(self):
        """Production mode and threshold of v19"""
        move = self.env["account.move"].browse(
            int(self._param("ou20.l10n_eg_edi_eta.move"))
        )
        self.assertEqual(move.company_id.l10n_eg_edi_api_mode, "production")
        self.assertEqual(
            float(self._param("l10n_eg_edi_eta.invoicing_threshold")), 50000
        )

    def test_product_code(self):
        """The ETA code of the variant holds for the company"""
        product = self.env["product.product"].search([("name", "=", "OU20 EG product")])
        self.assertTrue(product, "test data missing")
        move = self.env["account.move"].browse(
            int(self._param("ou20.l10n_eg_edi_eta.move"))
        )
        self.assertEqual(
            product.with_company(move.company_id).l10n_eg_eta_code, "EG-OU20-1"
        )
