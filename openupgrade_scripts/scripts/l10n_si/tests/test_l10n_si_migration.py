from odoo.tests import TransactionCase, tagged

from odoo.addons.openupgrade_framework import openupgrade_test


# Odoo deletes the obsolete tags at the end of the update
@tagged("-at_install", "post_install")
@openupgrade_test
class TestL10nSiMigration(TransactionCase):
    def test_obsolete_tags(self):
        """
        The tags v20 drops are off the taxes; one on journal items stays,
        archived, and its xmlid is noupdate
        """
        tags = self.env["account.account.tag"].with_context(active_test=False)
        self.assertFalse(
            self.env.ref(
                "l10n_si.account_account_tag_l10n_si_rp_A3", raise_if_not_found=False
            ),
            "a tag only on taxes is deleted",
        )
        for name in ("A3", "A4", "A5", "A6", "A7"):
            tag = self.env.ref(
                f"l10n_si.account_account_tag_l10n_si_rp_{name}",
                raise_if_not_found=False,
            )
            if tag:
                self.assertFalse(
                    self.env["account.tax.repartition.line"].search_count(
                        [("tag_ids", "in", tag.ids)]
                    ),
                    name,
                )
        self.env.cr.execute(
            "SELECT value FROM ir_config_parameter WHERE key = 'ou20.l10n_si.line'"
        )
        line_id = int((self.env.cr.fetchone() or ["0"])[0] or 0)
        self.assertTrue(line_id, "test data missing")
        kept = tags.browse(self.env.ref("l10n_si.account_account_tag_l10n_si_rp_A4").id)
        self.assertFalse(kept.active)
        self.assertIn(kept, self.env["account.move.line"].browse(line_id).tax_tag_ids)
        self.assertTrue(
            self.env["ir.model.data"]
            .search(
                [
                    ("module", "=", "l10n_si"),
                    ("name", "=", "account_account_tag_l10n_si_rp_A4"),
                ]
            )
            .noupdate
        )
