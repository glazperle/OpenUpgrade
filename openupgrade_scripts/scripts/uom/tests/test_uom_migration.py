from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestUomMigration(TransactionCase):
    def test_renamed_action(self):
        """
        Test that the unit action keeps its record under the v20 xmlid
        """
        old_id = int(
            self.env["ir.config_parameter"].get_str("openupgrade_test_uom.form_action")
        )
        self.assertEqual(self.env.ref("uom.uom_uom_action_list").id, old_id)
        self.assertFalse(
            self.env.ref("uom.product_uom_form_action", raise_if_not_found=False)
        )

    def test_noupdate_changes(self):
        """
        Test that the noupdate changes are loaded
        """
        self.assertEqual(self.env.ref("uom.product_uom_ton").name, "t")
