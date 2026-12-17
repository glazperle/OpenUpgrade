from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestPurchaseRequisitionMigration(TransactionCase):
    """
    Checked once all modules are loaded: purchase_alternative is installed
    after purchase_requisition, and obsolete records are removed at the end
    """

    test_tags = {"openupgrade", "post_install"}

    def _state(self, name):
        return self.env["ir.module.module"].search([("name", "=", name)]).state

    def test_purchase_alternative_installed(self):
        """Alternatives were used in v19: their v20 modules are installed"""
        self.assertEqual(self._state("purchase_alternative"), "installed")
        for bridge, dependency in (
            ("purchase_alternative_stock", "purchase_stock"),
            ("purchase_alternative_sale", "sale_purchase"),
        ):
            expected = (
                "installed" if self._state(dependency) == "installed" else "uninstalled"
            )
            self.assertEqual(self._state(bridge), expected, bridge)
        self.assertFalse(
            self.env.ref(
                "purchase_requisition.group_purchase_alternatives",
                raise_if_not_found=False,
            )
        )

    def test_alternative_rfqs_kept(self):
        """The linked RFQs and the company subtotal of their lines are kept"""
        rfq_a = self.env["purchase.order"].search(
            [("partner_ref", "=", "OU20 alternative A")]
        )
        rfq_b = self.env["purchase.order"].search(
            [("partner_ref", "=", "OU20 alternative B")]
        )
        self.assertEqual(len(rfq_a), 1)
        self.assertEqual(len(rfq_b), 1)
        self.assertTrue(rfq_a.purchase_group_id)
        self.assertEqual(rfq_a.purchase_group_id, rfq_b.purchase_group_id)
        # the group holds both RFQs, which alternative_po_ids relates to
        self.assertEqual(rfq_a.alternative_po_ids, rfq_a | rfq_b)
        self.assertEqual(rfq_b.order_line.price_total_cc, 27.0)
        model = self.env["ir.model"]._get("purchase.order.group")
        self.assertIn("purchase_alternative", model.modules)
        self.assertNotIn("purchase_requisition", model.modules)
        # the relation tables of the warning wizard have the v20 columns
        warning = self.env["purchase.alternative.warning"].create(
            {
                "po_ids": [(6, 0, rfq_a.ids)],
                "alternative_po_ids": [(6, 0, rfq_b.ids)],
            }
        )
        warning.invalidate_recordset()
        self.assertEqual(warning.po_ids, rfq_a)
        self.assertEqual(warning.alternative_po_ids, rfq_b)

    def test_agreement_lines(self):
        """Lines keep their unit, get a sequence and their amount"""
        requisition = self.env["purchase.requisition"].search(
            [("reference", "=", "OU20 agreement")]
        )
        self.assertEqual(len(requisition.line_ids), 3)
        dozen_line, unit_line, tie_line = requisition.line_ids.sorted(
            lambda line: line.id
        )
        self.assertEqual(dozen_line.uom_id, self.env.ref("uom.product_uom_dozen"))
        self.assertEqual(unit_line.uom_id, self.env.ref("uom.product_uom_unit"))
        self.assertEqual(requisition.line_ids.mapped("sequence"), [10, 10, 10])
        self.assertFalse(dozen_line.display_type)
        self.assertAlmostEqual(dozen_line.price_subtotal, 31.11)
        self.assertAlmostEqual(unit_line.price_subtotal, 1.0)
        self.assertAlmostEqual(tie_line.price_subtotal, 1.01)
        # the stored amounts are what v20 computes
        for line in requisition.line_ids:
            self.assertEqual(
                line.currency_id.compare_amounts(
                    line.price_subtotal,
                    line.currency_id.round(line.product_qty * line.price_unit),
                ),
                0,
            )
