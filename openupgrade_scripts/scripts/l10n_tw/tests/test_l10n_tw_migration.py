from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestL10nTwMigration(TransactionCase):
    def test_tag_of_line_48(self):
        """
        Both expressions of 'P VAT EX 73' find the one tag that the taxes
        carry
        """
        tags = (
            self.env["account.account.tag"]
            .with_context(active_test=False, lang="en_US")
            .search(
                [
                    ("country_id", "=", self.env.ref("base.tw").id),
                    ("applicability", "=", "taxes"),
                    ("name", "in", ["P VAT EX 73", " P VAT EX 73"]),
                ]
            )
        )
        self.assertEqual(tags.mapped("name"), ["P VAT EX 73"])
        expressions = self.env["account.report.expression"].search(
            [("engine", "=", "tax_tags"), ("formula", "like", "P VAT EX 73")]
        )
        self.assertTrue(expressions)
        for expression in expressions:
            self.assertEqual(expression._get_matching_tags(), tags)
