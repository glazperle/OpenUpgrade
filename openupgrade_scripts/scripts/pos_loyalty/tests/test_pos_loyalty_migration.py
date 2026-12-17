from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestPosLoyaltyMigration(TransactionCase):
    def test_card_id(self):
        """
        Test that reward lines keep the coupon they used, as card now
        """
        card = self.env["loyalty.card"].search([("code", "=", "OU20-COUPON-1")])
        order = self.env["pos.order"].search([("name", "=", "OU20 pos_loyalty order")])
        reward_line = order.lines.filtered("is_reward_line")
        self.assertEqual(reward_line.card_id, card)
        self.assertEqual(reward_line.points_cost, 1.0)
        self.assertFalse(
            self.env.ref(
                "pos_loyalty.field_pos_order_line__coupon_id", raise_if_not_found=False
            )
        )

    def test_card_id_topup(self):
        """
        Test that the line selling a gift card is linked to the card, the other
        lines of the order aren't
        """
        card = self.env["loyalty.card"].search([("code", "=", "OU20-GIFT-1")])
        order = self.env["pos.order"].search(
            [("name", "=", "OU20 pos_loyalty gift card order")]
        )
        gift_card_line = order.lines.filtered(
            lambda line: line.product_id.name == "OU20 pos_loyalty gift card"
        )
        self.assertEqual(gift_card_line.card_id, card)
        self.assertFalse((order.lines - gift_card_line).card_id)
