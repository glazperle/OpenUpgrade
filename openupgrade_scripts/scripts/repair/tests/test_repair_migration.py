from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestRepairMigration(TransactionCase):
    def test_under_repair(self):
        """A repair under repair is confirmed, keeps its unit and can be ended"""
        repair = self.env["repair.order"].search([("name", "=", "OU20 under repair")])
        self.assertEqual(repair.state, "confirmed")
        self.assertEqual(repair.uom_id, self.env.ref("uom.product_uom_dozen"))
        repair.action_repair_end()
        self.assertEqual(repair.state, "done")

    def _order_repairs(self, reference):
        order = self.env["sale.order"].search([("client_order_ref", "=", reference)])
        repairs = order.repair_order_ids.sorted("id")
        self.assertEqual(len(repairs), 2)
        return order, repairs

    def test_invoice_ids(self):
        """The invoice of both repairs of a sale order belongs to the first one"""
        order, repairs = self._order_repairs("OU20 repair order")
        invoice = order.invoice_ids
        self.assertEqual(len(invoice), 1)
        self.assertEqual(invoice.repair_order_id, repairs[0])
        self.assertEqual(repairs[0].invoice_ids, invoice)
        self.assertEqual(repairs[0].invoice_count, 1)
        self.assertFalse(repairs[1].invoice_ids)

    def test_invoice_ids_invoiced_repair(self):
        """The invoice belongs to the repair whose line it invoices"""
        order, repairs = self._order_repairs("OU20 repair order, first cancelled")
        self.assertEqual(repairs[0].state, "cancel")
        invoice = order.invoice_ids
        self.assertEqual(len(invoice), 1)
        self.assertEqual(invoice.repair_order_id, repairs[1])
        self.assertFalse(repairs[0].invoice_ids)
