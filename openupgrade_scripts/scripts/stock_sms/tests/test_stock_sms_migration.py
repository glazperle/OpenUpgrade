from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestStockSmsMigration(TransactionCase):
    def test_noupdate_changes(self):
        """
        Test that the delivery SMS gets the v20 text for orders collected in store
        and the outdated translation of the body is gone (the module's v20
        translations are loaded after the migration script)
        """
        template = self.env.ref("stock_sms.sms_template_data_stock_delivery")
        self.assertIn("has been collected", template.body)
        self.env.flush_all()
        self.env.cr.execute(
            "SELECT body->>'fr_FR' FROM sms_template WHERE id=%s",
            (template.id,),
        )
        self.assertNotIn("OU20 translation", self.env.cr.fetchone()[0] or "")
