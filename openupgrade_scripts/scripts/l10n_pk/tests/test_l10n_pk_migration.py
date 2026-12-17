from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestL10nPkMigration(TransactionCase):
    def test_vat_label(self):
        """Pakistan gets the tax id label of v20"""
        self.assertEqual(self.env.ref("base.pk").vat_label, "Business Identification")
