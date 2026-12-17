from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestPosIminMigration(TransactionCase):
    def _config(self, name):
        return self.env["pos.config"].search([("name", "=", f"OU20 pos_imin {name}")])

    def test_imin_printers(self):
        """
        Test that configurations using other devices get an iMin receipt printer
        with their cash drawer setting, and the others none
        """
        for name, use_cashdrawer in (("drawer", True), ("printer", False)):
            printer = self._config(name).receipt_printer_ids.filtered(
                lambda printer: printer.printer_type == "imin"
            )
            self.assertEqual(len(printer), 1)
            self.assertEqual(printer.use_type, "receipt")
            self.assertEqual(printer.use_cashdrawer, use_cashdrawer)
        self.assertFalse(
            self._config("none").receipt_printer_ids.filtered(
                lambda printer: printer.printer_type == "imin"
            )
        )
