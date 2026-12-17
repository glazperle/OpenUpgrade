from unittest import SkipTest

from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestCertificateMigration(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        if (
            not cls.env["certificate.certificate"]
            .with_context(active_test=False)
            .search([("name", "=", "OU20 signing")])
        ):
            raise SkipTest("certificate was installed during the migration")

    def test_ca_scope(self):
        """
        Test that the CA certificates v19 added from a chain get the scope 'ca',
        the uploaded certificate keeps its scope
        """
        Certificate = self.env["certificate.certificate"].with_context(
            active_test=False
        )
        ca = Certificate.search([("name", "=", "OU20 Test CA (CA)")])
        signing = Certificate.search([("name", "=", "OU20 signing")])
        self.assertEqual(len(ca), 1)
        self.assertEqual(ca.scope, "ca")
        self.assertFalse(signing.scope)
