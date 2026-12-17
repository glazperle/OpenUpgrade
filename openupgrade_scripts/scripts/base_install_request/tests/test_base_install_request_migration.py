from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestBaseInstallRequestMigration(TransactionCase):
    def test_obsolete_template_deleted(self):
        """
        Test that the mail template replaced by a QWeb view is deleted
        """
        self.assertFalse(
            self.env.ref(
                "base_install_request.mail_template_base_install_request",
                raise_if_not_found=False,
            )
        )
