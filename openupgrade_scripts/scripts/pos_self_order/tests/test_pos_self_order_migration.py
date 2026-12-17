from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestPosSelfOrderMigration(TransactionCase):
    def test_delivery_distance(self):
        """
        Test that existing presets keep delivering to any address, without a
        sender address that has no coordinates, and that new ones get the
        default limit
        """
        preset = self.env["pos.preset"].search(
            [("name", "=", "OU20 pos_self_order delivery")]
        )
        self.assertEqual(preset.service_at, "delivery")
        self.env.cr.execute(
            "SELECT delivery_max_distance_km FROM pos_preset WHERE id=%s", (preset.id,)
        )
        self.assertEqual(self.env.cr.fetchone()[0], 0)
        self.assertFalse(preset.delivery_from_address)
        defaults = self.env["pos.preset"].default_get(["delivery_max_distance_km"])
        self.assertEqual(defaults["delivery_max_distance_km"], 10)

    def test_mail_templates(self):
        """
        Test that the mail templates link to the receipt
        """
        for xmlid in (
            "pos_self_order.delivery_email_template",
            "pos_self_order.takeout_email_template",
        ):
            template = self.env.ref(xmlid)
            self.assertIn("/pos-self-order/receipt/", template.body_html)
            self.assertEqual(
                template.description,
                "Sent to customers with a link to download their receipt",
            )


@openupgrade_test
class TestPosSelfOrderMigrationEnd(TransactionCase):
    """After the end-migration, once pos_self_order_sms is installed"""

    test_tags = {"openupgrade", "post_install"}

    def test_preset_without_sms_receipt(self):
        """
        Test that the presets of pos_restaurant send no SMS receipt for self orders,
        as in v19
        """
        if "sms_receipt_template_id" not in self.env["pos.preset"]._fields:
            self.skipTest("pos_self_order_sms is not installed")
        for xmlid in (
            "pos_restaurant.pos_takeout_preset",
            "pos_restaurant.pos_delivery_preset",
        ):
            preset = self.env.ref(xmlid, False)
            if preset:
                self.assertFalse(preset.sms_receipt_template_id, xmlid)
