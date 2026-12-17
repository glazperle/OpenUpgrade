from odoo.tests import TransactionCase, tagged

from odoo.addons.openupgrade_framework import openupgrade_test


# the obsolete report expressions are unlinked at the end of the update
@tagged("-at_install", "post_install")
@openupgrade_test
class TestL10nAuMigration(TransactionCase):
    def test_bas_tags(self):
        """
        The tags of the BAS reports stay on the taxes when the GST report of
        v19, which used them too, is removed
        """
        self.env.cr.execute(
            "SELECT value FROM ir_config_parameter WHERE key = 'ou20.l10n_au.taxes'"
        )
        ids = (self.env.cr.fetchone() or [""])[0]
        taxes = self.env["account.tax"].browse(int(i) for i in ids.split(",") if i)
        self.assertTrue(taxes, "test data missing")
        tag_names = set(
            taxes.repartition_line_ids.tag_ids.filtered("active").mapped("name")
        )
        for name in ("W4", "1C", "7A", "F1"):
            self.assertIn(name, tag_names)

    def test_bsb(self):
        """The BSB is the clearing number of the bank account"""
        account = self.env["res.partner.bank"].search(
            [("account_number", "=", "OU20AU0001")]
        )
        self.assertTrue(account, "test data missing")
        self.assertEqual(
            account.clearing_label_id, self.env.ref("base.clearing_label_au")
        )
        self.assertEqual(account.clearing_number, "123-456")
