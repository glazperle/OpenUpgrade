from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestL10nInMigration(TransactionCase):
    def _company(self):
        return self.env["res.company"].search([("name", "=", "OU20 IN company")])

    def test_tds_taxes(self):
        """TDS taxes of v19 are withholding taxes of sales and purchases"""
        taxes = self.env["account.tax"].search(
            [("name", "in", ("OU20 IN tds_sale", "OU20 IN tds_purchase"))]
        )
        self.assertEqual(len(taxes), 2, "test data missing")
        expected = {"OU20 IN tds_sale": "sale", "OU20 IN tds_purchase": "purchase"}
        for tax in taxes:
            self.assertEqual(tax.l10n_in_tax_type, "tds", tax.name)
            self.assertEqual(tax.type_tax_use, expected[tax.name], tax.name)
            self.assertTrue(tax.is_withholding_tax, tax.name)

    def test_gst_registration(self):
        """A company registered under GST uses the regular scheme"""
        company = self._company()
        self.assertEqual(company.l10n_in_gst_registration_type, "regular")

    def test_withholding_account(self):
        """The TDS account is the withholding tax base account"""
        company = self._company()
        self.env.cr.execute(
            "SELECT l10n_in_withholding_account_id FROM res_company WHERE id = %s",
            (company.id,),
        )
        v19_account = self.env.cr.fetchone()[0]
        self.assertTrue(v19_account, "test data missing")
        self.assertEqual(company.withholding_tax_base_account_id.id, v19_account)

    def test_legacy_gstr_section(self):
        """Legacy purchase sections are out of scope"""
        self.env.cr.execute(
            "SELECT value FROM ir_config_parameter WHERE key = 'ou20.l10n_in.line'"
        )
        line = self.env["account.move.line"].browse(int(self.env.cr.fetchone()[0]))
        self.assertEqual(line.l10n_in_gstr_section, "purchase_out_of_scope")
