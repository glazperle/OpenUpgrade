from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestL10nDkMigration(TransactionCase):
    def test_oioubl_format(self):
        """Partners on OIOUBL 2.01 use OIOUBL 2.1"""
        partner = self.env["res.partner"].search([("name", "=", "OU20 DK partner")])
        self.assertTrue(partner, "test data missing")
        self.assertEqual(partner.invoice_edi_format, "oioubl_21")
