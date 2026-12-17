from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestL10nHrKunaMigration(TransactionCase):
    def test_tag_names(self):
        """
        The tag of line I.2.3 has the collapsed name the chart template looks
        for, and the report expression still finds it
        """
        tag = (
            self.env["account.account.tag"]
            .with_context(active_test=False, lang="en_US")
            .search(
                [
                    ("country_id", "=", self.env.ref("base.hr").id),
                    ("applicability", "=", "taxes"),
                    ("name", "=", "I.2.3. Tuzemne - bez prava odbitka"),
                ]
            )
        )
        self.assertEqual(len(tag), 1)
        expressions = self.env["account.report.expression"].search(
            [("engine", "=", "tax_tags"), ("formula", "like", "I.2.3. Tuzemne")]
        )
        self.assertTrue(expressions)
        for expression in expressions:
            self.assertEqual(expression.formula, " ".join(expression.formula.split()))
            self.assertIn(tag, expression._get_matching_tags())
