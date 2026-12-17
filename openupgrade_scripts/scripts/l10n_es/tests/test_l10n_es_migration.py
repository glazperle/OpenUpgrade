from odoo.tests import TransactionCase, tagged

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestL10nEsMigration(TransactionCase):
    def _move(self, ref):
        move = self.env["account.move"].search([("ref", "=", ref)])
        self.assertTrue(move, f"test data missing: {ref}")
        return move

    def test_invoice_type(self):
        """Simplified invoices of v19 are F2, the others keep F1"""
        self.assertEqual(self._move("OU20 ES simplified").l10n_es_invoice_type, "F2")
        self.assertEqual(self._move("OU20 ES regular").l10n_es_invoice_type, "F1")

    def test_special_vat_regime(self):
        """The Veri*Factu special regime is the special VAT regime of l10n_es"""
        self.env.cr.execute(
            """
            SELECT 1 FROM information_schema.columns
            WHERE table_name = 'res_company'
                AND column_name = 'l10n_es_edi_verifactu_special_vat_regime'
            """
        )
        if not self.env.cr.fetchone():
            self.skipTest("l10n_es_edi_verifactu was not installed in v19")
        company = self._move("OU20 ES regular").company_id
        self.assertEqual(company.l10n_es_special_vat_regime, "equivalence_surcharge")

    def test_tax_applicability(self):
        """Taxes without applicability get the one of their template"""
        company = self._move("OU20 ES regular").company_id
        tax = (
            self.env["account.chart.template"]
            .with_company(company)
            .ref("account_tax_template_s_iva21b")
        )
        self.assertEqual(tax.l10n_es_applicability, "01")

    def test_tax_regime_code(self):
        """Taxes get the VAT regime code of their template"""
        company = self._move("OU20 ES regular").company_id
        tax = (
            self.env["account.chart.template"]
            .with_company(company)
            .ref("account_tax_template_s_iva0_g_e")
        )
        self.assertEqual(tax.l10n_es_regime_code, "02_sale")

    def test_dua_products(self):
        """
        The DUA product used by an entry stays; Odoo does not try to delete the
        products that are kept
        """
        bill = self._move("OU20 ES DUA")
        product = self.env.ref("l10n_es.product_dua_valuation_21")
        self.assertEqual(bill.invoice_line_ids.product_id, product)
        self.assertFalse(
            self.env["ir.model.data"].search(
                [
                    ("module", "=", "l10n_es"),
                    ("name", "like", "product_dua_valuation_%"),
                    ("noupdate", "=", False),
                ]
            )
        )


# the end-migration runs after the at_install tests
@tagged("-at_install", "post_install")
@openupgrade_test
class TestL10nEsChartMigration(TransactionCase):
    def test_canary_chart(self):
        """A company on a Canary chart uses the common chart of the same kind"""
        company = self.env["res.company"].search(
            [("name", "=", "OU20 ES canary company")]
        )
        self.assertTrue(company, "test data missing")
        self.assertEqual(company.chart_template, "es_pymes")
        self.assertIn(
            company.chart_template,
            self.env["account.chart.template"]._get_chart_template_mapping(),
        )
