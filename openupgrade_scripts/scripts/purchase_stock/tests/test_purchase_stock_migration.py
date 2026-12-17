from odoo import fields
from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestPurchaseStockMigration(TransactionCase):
    def _order(self, reference):
        return self.env["purchase.order"].search([("partner_ref", "=", reference)])

    def test_date_promised_confirmed(self):
        """Lines of a confirmed order are promised for their planned date"""
        order = self._order("OU20 stock confirmed")
        lines = order.order_line.filtered("product_id")
        self.assertEqual(len(lines), 2)
        for line in lines:
            self.assertTrue(line.date_promised)
            self.assertEqual(line.date_promised, line.date_planned)
        self.assertFalse(order.order_line.filtered("display_type").date_promised)
        self.assertEqual(
            order.date_promised, fields.Datetime.to_datetime("2026-04-07 08:00:00")
        )

    def test_date_promised_cancelled(self):
        """A cancelled order keeps the promise only if it had been confirmed"""
        order = self._order("OU20 stock cancelled after confirmation")
        self.assertEqual(order.state, "cancel")
        self.assertEqual(
            order.date_promised, fields.Datetime.to_datetime("2026-04-07 08:00:00")
        )
        never = self._order("OU20 stock cancelled draft")
        self.assertFalse(any(never.order_line.mapped("date_promised")))
        self.assertFalse(never.date_promised)

    def test_date_promised_draft(self):
        order = self._order("OU20 stock draft")
        self.assertFalse(any(order.order_line.mapped("date_promised")))
        self.assertFalse(order.date_promised)

    def test_forecasted_location(self):
        """location_final_id is renamed to forecasted_location_id"""
        lines = self._order("OU20 stock confirmed").order_line.filtered("product_id")
        self.assertEqual(
            lines.forecasted_location_id, self.env.ref("stock.stock_location_customers")
        )

    def test_days_to_purchase(self):
        """The float is cast to whole days"""
        self.assertEqual(self.env.ref("base.main_company").days_to_purchase, 3)

    def test_receipt_status(self):
        """The moved field keeps its value"""
        self.assertEqual(self._order("OU20 stock confirmed").receipt_status, "pending")
