from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestL10nTrMigration(TransactionCase):
    def test_tax_office(self):
        """The partner keeps its tax office, now a record of l10n_tr"""
        partner = self.env["res.partner"].search([("name", "=", "OU20 TR partner")])
        self.assertTrue(partner, "test data missing")
        office = self.env.ref("l10n_tr.tax_office_001")
        self.assertEqual(partner.l10n_tr_tax_office_id, office)
        self.assertEqual(office.name, "Akseki Malmüdürlüğü")
        self.assertEqual(
            self.env["l10n_tr.tax.office"].search_count([]),
            self.env["ir.model.data"].search_count(
                [("model", "=", "l10n_tr.tax.office"), ("module", "=", "l10n_tr")]
            ),
            "each tax office exists once",
        )
