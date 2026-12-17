from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestLoyaltyMigration(TransactionCase):
    def _card(self, code):
        return self.env["loyalty.card"].search([("code", "=", code)])

    def test_points(self):
        """The v19 balance of each card is the sum of its history"""
        expected = {"OU20-BOTH": 45, "OU20-NOHIST": 100, "OU20-LESS": 10, "OU20-NEG": 6}
        for code, points in expected.items():
            self.assertEqual(self._card(code).points, points, code)

    def test_history_lines(self):
        """Lines award or consume, never both and never negative amounts"""
        cards = self.env["loyalty.card"].search([("code", "like", "OU20-%")])
        lines = self.env["loyalty.history"].search([("card_id", "in", cards.ids)])
        for line in lines:
            self.assertTrue(line.issued == 0 or line.used == 0)
            self.assertGreaterEqual(min(line.issued, line.used), 0)
            self.assertTrue(line.points_changed_date)
        both = lines.filtered(lambda h: h.card_id.code == "OU20-BOTH")
        self.assertEqual(
            sorted((h.issued, h.used) for h in both), [(0, 5), (20, 0), (30, 0)]
        )
        neg = lines.filtered(lambda h: h.card_id.code == "OU20-NEG")
        self.assertEqual(sorted((h.issued, h.used) for h in neg), [(0, 4), (10, 0)])
        adjusted = lines.filtered(
            lambda h: (
                h.card_id.code in ("OU20-NOHIST", "OU20-LESS")
                and h.description == "Balance before the upgrade"
            )
        )
        self.assertEqual(
            sorted((h.card_id.code, h.issued, h.used) for h in adjusted),
            [("OU20-LESS", 0, 10), ("OU20-NOHIST", 100, 0)],
        )

    def test_consumptions_linked(self):
        """Consumptions of v19 draw from the awards of v19, they are no debts"""
        cards = self.env["loyalty.card"].search([("code", "like", "OU20-%")])
        consumptions = self.env["loyalty.history"].search(
            [("card_id", "in", cards.ids), ("used", ">", 0)]
        )
        self.assertEqual(len(consumptions), 3)
        for line in consumptions:
            award = line.linked_loyalty_history_id
            self.assertTrue(award, line.description)
            self.assertEqual(award.card_id, line.card_id)
            self.assertGreater(award.issued, 0)
