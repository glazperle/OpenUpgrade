from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestMrpMigration(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.dozen = cls.env.ref("uom.product_uom_dozen")
        cls.productions = cls.env["mrp.production"].search(
            [("origin", "in", ("OU20 partly planned", "OU20 planned"))]
        )
        cls.partly_planned = cls.productions.filtered(
            lambda p: p.origin == "OU20 partly planned"
        )
        cls.planned = cls.productions - cls.partly_planned

    def test_units_of_measure(self):
        """The units of BoMs, orders and capacities are kept (renamed to uom_id)"""
        bom = self.partly_planned.bom_id
        self.assertEqual(bom.uom_id, self.dozen)
        self.assertEqual(bom.bom_line_ids.uom_id, self.dozen)
        self.assertEqual(bom.byproduct_ids.uom_id, self.dozen)
        self.assertEqual(self.productions.uom_id, self.dozen)
        capacity = (
            self.env["mrp.workcenter"]
            .search([("name", "=", "OU20 workcenter")])
            .capacity_ids
        )
        self.assertEqual(capacity.uom_id, self.dozen)
        unbuild = self.env["mrp.unbuild"].search(
            [("product_id.name", "=", "OU20 mrp lot product")]
        )
        self.assertEqual(unbuild.uom_id, self.env.ref("uom.product_uom_unit"))

    def test_forecasted_location(self):
        """location_final_id is kept as forecasted_location_id"""
        warehouse = self.partly_planned.picking_type_id.warehouse_id
        self.assertEqual(
            self.productions.forecasted_location_id, warehouse.lot_stock_id
        )

    def test_durations(self):
        """The stored durations of an order are the sums over its work orders"""
        workorders = self.partly_planned.workorder_ids
        self.assertEqual(len(workorders), 2)
        self.assertAlmostEqual(self.partly_planned.duration, 20.0)
        self.assertAlmostEqual(
            self.partly_planned.duration_expected,
            sum(workorders.mapped("duration_expected")),
        )
        self.assertTrue(self.partly_planned.duration_expected)

    def test_is_planned(self):
        """
        An order is planned when all its work orders are planned, and not planned
        without work orders
        """
        self.assertFalse(self.partly_planned.is_planned)
        self.assertTrue(self.planned.is_planned)
        unplanned = self.env["mrp.production"].search(
            [("origin", "=", "OU20 no work orders")]
        )
        self.assertTrue(unplanned, "test data missing")
        self.assertFalse(unplanned.workorder_ids)
        self.assertFalse(unplanned.is_planned)

    def test_state_subtypes(self):
        """Messages and followers of the v19 state subtypes use mt_mo_state"""
        state = self.env.ref("mrp.mt_mo_state")
        message = self.partly_planned.message_ids.filtered(
            lambda m: "OU20 mrp state message" in (m.body or "")
        )
        self.assertEqual(message.subtype_id, state)
        follower = self.partly_planned.message_follower_ids.filtered(
            lambda f: f.partner_id.name == "OU20 mrp follower"
        )
        self.assertIn(state, follower.subtype_ids)
        for name in (
            "mrp_mo_in_cancelled",
            "mrp_mo_in_confirmed",
            "mrp_mo_in_done",
            "mrp_mo_in_progress",
            "mrp_mo_in_to_close",
        ):
            self.assertFalse(self.env.ref(f"mrp.{name}", raise_if_not_found=False))

    def test_draft_scraps(self):
        """Draft scraps of an order are scrap moves linked to the order"""
        moves = self.env["stock.move"].search(
            [
                ("is_scrap", "=", True),
                "|",
                ("production_id", "=", self.partly_planned.id),
                ("raw_material_production_id", "=", self.partly_planned.id),
            ]
        )
        self.assertEqual(len(moves), 2)
        self.assertEqual(set(moves.mapped("state")), {"draft"})
        # like a draft scrap of v20: validation sets the final field
        self.assertEqual(moves.production_id, self.partly_planned)
        self.assertFalse(moves.raw_material_production_id)
        self.assertEqual(set(moves.mapped("origin")), {self.partly_planned.name})
        self.assertEqual(self.partly_planned.scrap_count, 2)
        # scrap moves are no components or finished moves of the order
        self.assertFalse(moves & self.partly_planned.move_raw_ids)
        self.assertFalse(moves & self.partly_planned.move_finished_ids)

    def test_package_history(self):
        """The package history of a done order is linked to the order"""
        production = self.env["mrp.production"].search([("origin", "=", "OU20 packed")])
        self.assertEqual(production.state, "done")
        self.assertEqual(
            production.package_history_ids.package_id.mapped("name"), ["OU20-MRP-PACK"]
        )
        self.assertEqual(
            production._get_packages_for_print().mapped("name"), ["OU20-MRP-PACK"]
        )

    def test_unbuild_lots(self):
        """The lot of an unbuild order is kept in lot_ids"""
        unbuild = self.env["mrp.unbuild"].search(
            [("product_id.name", "=", "OU20 mrp lot product")]
        )
        self.assertEqual(unbuild.lot_ids.mapped("name"), ["OU20-MRP-LOT"])

    def test_picking_type(self):
        """Lot label formats of stock, the allocation report flag is kept"""
        picking_type = self.partly_planned.picking_type_id
        self.assertEqual(picking_type.done_mrp_lot_label_to_print, "zpl_lots")
        self.assertEqual(picking_type.generated_mrp_lot_label_to_print, "4x12_lots")
        # a user had mrp.group_mrp_reception_report
        self.assertTrue(picking_type.auto_show_allocation_report)
