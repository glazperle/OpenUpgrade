from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestSaleGelatoMigration(TransactionCase):
    def test_order_status_template(self):
        """Test that the order status template uses the v20 email layout"""
        self.assertEqual(
            self.env.ref("sale_gelato.order_status_update").email_layout_xmlid,
            "mail.mail_notification_layout",
        )
