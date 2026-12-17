import json

from odoo import Command
from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestWebsiteSaleCollectMigration(TransactionCase):
    def test_provider_on_site(self):
        """
        Test that the pay on site provider gets the v20 form and keeps its
        message and its method
        """
        provider = self.env.ref("website_sale_collect.payment_provider_on_site")
        self.assertEqual(
            provider.redirect_form_view_id,
            self.env.ref("payment.generic_redirect_form"),
        )
        self.assertEqual(provider.sequence, 40)
        self.assertIn("OU20 pay at the counter", provider.pending_msg)
        method = self.env.ref("website_sale_collect.payment_method_pay_on_site")
        self.assertEqual(method.provider_id, provider)

    def test_provider_on_site_disabled(self):
        """
        Test that the provider disabled in v19 is archived and live once
        unarchived, as the v20 data creates it in a new database
        """
        provider = self.env.ref("website_sale_collect.payment_provider_on_site")
        self.assertFalse(provider.active)
        self.assertTrue(provider.is_live)

    def test_pickup_delivery_method_first(self):
        """
        Test that a v19 pickup point address gets the delivery method of its
        order with a delivery method with pickup points, before a later order
        with another delivery method
        """
        stored = self.env["ir.config_parameter"].get_str(
            "openupgrade_test_website_sale_collect.pickup"
        )
        self.assertTrue(stored, "test data missing")
        ids = [int(x) for x in stored.split(",")]
        pickup_address = self.env["res.partner"].browse(ids[1])
        in_store = self.env["delivery.carrier"].browse(ids[2])
        self.assertEqual(pickup_address.pickup_delivery_method_id, in_store)


@openupgrade_test
class TestWebsiteSaleCollectMigrationEnd(TransactionCase):
    """After the end-migration of website_sale_stock"""

    test_tags = {"openupgrade", "post_install"}

    def test_cart_pickup_location(self):
        """
        Test that an open cart with a store chosen in v19 gets the pickup point
        address and the warehouse of the store, with the fiscal position and
        taxes that choosing the store gives in v20 on a cart in the same state
        """
        stored = self.env["ir.config_parameter"].get_str(
            "openupgrade_test_website_sale_collect.pickup"
        )
        self.assertTrue(stored, "test data missing")
        ids = [int(x) for x in stored.split(",")]
        customer = self.env["res.partner"].browse(ids[0])
        in_store = self.env["delivery.carrier"].browse(ids[2])
        cart = self.env["sale.order"].browse(ids[3])
        product = self.env["product.product"].browse(ids[4])
        address = cart.partner_shipping_id
        self.assertEqual(address.pickup_delivery_method_id, in_store)
        self.assertEqual(address.parent_id, customer)
        self.assertEqual(address.street, "OU20 store street 1")
        self.assertEqual(address.country_id.code, "IS")
        data = address.pickup_location_data
        self.assertEqual(data["name"], "OU20 collect store")
        self.assertEqual(cart.warehouse_id.id, data["id"])
        # the same choice on a v20 cart in the state of the cart before the
        # migration (fiscal position and taxes of v19)
        stored_taxes = self.env["ir.config_parameter"].get_str(
            "openupgrade_test_website_sale_collect.cart_taxes"
        )
        self.assertTrue(stored_taxes, "test data missing")
        fiscal_position_id, *tax_ids = [int(x) for x in stored_taxes.split(",")]
        new_cart = self.env["sale.order"].create(
            {
                "partner_id": customer.id,
                "carrier_id": in_store.id,
                "company_id": cart.company_id.id,
                "order_line": [Command.create({"product_id": product.id})],
            }
        )
        new_cart.fiscal_position_id = fiscal_position_id or False
        new_cart.order_line.tax_ids = [Command.set(tax_ids)]
        new_cart.set_pickup_location(json.dumps(data))
        self.assertEqual(new_cart.partner_shipping_id, address)
        self.assertEqual(new_cart.fiscal_position_id, cart.fiscal_position_id)
        self.assertEqual(new_cart.order_line.tax_ids, cart.order_line.tax_ids)

    def test_quotation_on_pickup_point_of_other_method(self):
        """
        Test that a quotation delivered to the pickup point address of another
        delivery method gets its own pickup point again
        """
        stored = self.env["ir.config_parameter"].get_str(
            "openupgrade_test_website_sale_collect.pickup"
        )
        self.assertTrue(stored, "test data missing")
        ids = [int(x) for x in stored.split(",")]
        self.assertEqual(len(ids), 9, "test data missing")
        in_store = self.env["delivery.carrier"].browse(ids[2])
        other_address = self.env["res.partner"].browse(ids[6])
        other_in_store = self.env["delivery.carrier"].browse(ids[7])
        changed = self.env["sale.order"].browse(ids[8])
        self.assertEqual(other_address.pickup_delivery_method_id, other_in_store)
        address = changed.partner_shipping_id
        self.assertNotEqual(address, other_address)
        self.assertEqual(address.pickup_delivery_method_id, in_store)
        self.assertEqual(address.name, "OU20 collect store again")
