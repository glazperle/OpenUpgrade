from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestWebsitePaymentMigration(TransactionCase):
    def test_donation_mail_body(self):
        """Test that the noupdate template of the v19 donation email is gone"""
        self.assertFalse(self.env.ref("website_payment.donation_mail_body", False))
