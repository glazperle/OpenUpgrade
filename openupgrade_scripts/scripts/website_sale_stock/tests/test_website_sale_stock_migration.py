from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestWebsiteSaleStockMigration(TransactionCase):
    def test_stock_notification(self):
        """
        Test that a partner waiting for a product to be back in stock gets a
        stock notification of a website
        """
        stored = self.env["ir.config_parameter"].get_str(
            "openupgrade_test_website_sale_stock.ids"
        )
        self.assertTrue(stored, "test data missing")
        product_id, partner_id = (int(x) for x in stored.split(","))
        notification = self.env["product.stock.notification"].search(
            [("product_id", "=", product_id), ("partner_id", "=", partner_id)]
        )
        self.assertEqual(len(notification), 1)
        self.assertTrue(notification.website_id)

    def _pickup_data(self):
        stored = self.env["ir.config_parameter"].get_str(
            "openupgrade_test_website_sale_stock.pickup"
        )
        self.assertTrue(stored, "test data missing")
        ids = [int(x) for x in stored.split(",")]
        partners = self.env["res.partner"].with_context(active_test=False)
        return (
            *partners.browse(ids[:5]),
            *self.env["delivery.carrier"].browse(ids[5:7]),
        )

    def test_pickup_delivery_method(self):
        """
        Test that a pickup point address gets the delivery method of its latest
        order with pickup point data, else of its latest order, and that other
        addresses get none
        """
        (
            _customer,
            latest,
            fallback,
            orphan,
            ordinary,
            carrier_old,
            carrier_new,
        ) = self._pickup_data()
        self.assertEqual(latest.pickup_delivery_method_id, carrier_new)
        self.assertEqual(fallback.pickup_delivery_method_id, carrier_old)
        self.assertFalse(orphan.pickup_delivery_method_id)
        self.assertFalse(ordinary.pickup_delivery_method_id)

    def test_pickup_cancelled_order_last(self):
        """
        Test that a cancelled order counts after the other orders to the address
        """
        ids = (
            self.env["ir.config_parameter"]
            .get_str("openupgrade_test_website_sale_stock.pickup")
            .split(",")
        )
        self.assertEqual(len(ids), 8, "test data missing")
        cancelled = self.env["res.partner"].browse(int(ids[7]))
        carrier_old = self._pickup_data()[5]
        self.assertEqual(cancelled.pickup_delivery_method_id, carrier_old)

    def test_pickup_address_not_delivery_address(self):
        """
        Test that the pickup point addresses are no delivery addresses of the
        customer, and that choosing the same pickup point again finds the
        address instead of creating another one
        """
        (
            customer,
            latest,
            fallback,
            _orphan,
            ordinary,
            _carrier_old,
            carrier_new,
        ) = self._pickup_data()
        addresses = self.env["res.partner"].search(
            customer._get_delivery_address_domain()
        )
        self.assertIn(ordinary, addresses)
        self.assertNotIn(latest, addresses)
        self.assertNotIn(fallback, addresses)
        found = self.env["res.partner"]._address_from_json(
            {
                "id": f"OU20-{latest.id}",
                "name": latest.name,
                "street": latest.street,
                "city": latest.city,
                "zip_code": latest.zip,
                "country_code": latest.country_id.code,
            },
            customer,
            pickup_delivery_method_id=carrier_new.id,
        )
        self.assertEqual(found, latest)
