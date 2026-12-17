from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestStockDeliveryMigration(TransactionCase):
    def _partner(self, name):
        return self.env["res.partner"].search([("name", "=", name)])

    def test_hs_code_on_variants(self):
        """Every variant has the HS code and origin of its v19 template"""
        template = self.env["product.template"].search([("name", "=", "OU20 customs")])
        variants = template.with_context(active_test=False).product_variant_ids
        self.assertEqual(len(variants), 2)
        for variant in variants:
            self.assertEqual(variant.hs_code, "49019900")
            self.assertEqual(variant.country_of_origin, self.env.ref("base.be"))
        # the template shows the value of its single active variant
        self.assertEqual(template.hs_code, "49019900")

    def test_pickup_location_data(self):
        """The pickup point data of the latest order is on the pickup address"""
        pickup = self._partner("OU20 pickup point")
        self.assertEqual(pickup.pickup_location_data["id"], "OU20-1")
        self.assertFalse(self._partner("OU20 pickup customer").pickup_location_data)

    def test_pickup_location_data_emptied(self):
        """A latest order without pickup point data doesn't count"""
        pickup = self._partner("OU20 pickup point reset")
        self.assertEqual(pickup.pickup_location_data["id"], "OU20-2")

    def test_pickup_location_data_not_pickup_address(self):
        """A delivery address not flagged as pickup point gets no data"""
        self.assertFalse(self._partner("OU20 reused address").pickup_location_data)

    def test_config_menu_groups(self):
        """
        v20 stock_delivery opens the inventory configuration menu to all users
        (its groups are replaced, not linked) and restricts the products section
        to stock managers. Loading the data does this over the v19 groups, so
        stock keeps no script for this menu (its own data has the same groups in
        v19 and v20).
        """
        manager = self.env.ref("stock.group_stock_manager")
        self.assertNotIn(
            manager, self.env.ref("stock.menu_stock_config_settings").group_ids
        )
        self.assertIn(
            manager, self.env.ref("stock.menu_product_in_config_stock").group_ids
        )
