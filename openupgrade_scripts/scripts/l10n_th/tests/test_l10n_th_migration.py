from odoo.tests import TransactionCase, tagged

from odoo.addons.openupgrade_framework import openupgrade_test


# the obsolete report expressions are unlinked at the end of the update
@tagged("-at_install", "post_install")
@openupgrade_test
class TestL10nThMigration(TransactionCase):
    def test_withholding_tags(self):
        """
        The v19 tags of the dropped PND3/PND53 reports are the tag records of
        v20 and stay on the taxes
        """
        self.env.cr.execute(
            "SELECT value FROM ir_config_parameter WHERE key = 'ou20.l10n_th.taxes'"
        )
        ids = (self.env.cr.fetchone() or [""])[0]
        taxes = self.env["account.tax"].browse(int(i) for i in ids.split(",") if i)
        self.assertTrue(taxes, "test data missing")
        for name in (
            "tag_th_pnd3",
            "tag_th_income_pnd3",
            "tag_th_pnd53",
            "tag_th_income_pnd53",
        ):
            tag = self.env.ref(f"l10n_th.{name}")
            self.assertTrue(tag.active, name)
            self.assertEqual(
                self.env["account.account.tag"].search_count(
                    [
                        ("name", "=", tag.name),
                        ("country_id", "=", tag.country_id.id),
                        ("applicability", "=", "taxes"),
                    ]
                ),
                1,
                name,
            )
            self.assertIn(tag, taxes.repartition_line_ids.tag_ids, name)
