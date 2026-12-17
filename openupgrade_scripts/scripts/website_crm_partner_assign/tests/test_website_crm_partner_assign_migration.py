from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestWebsiteCrmPartnerAssignMigration(TransactionCase):
    def test_grade_publication(self):
        """
        Test that the publication fields of the grades, moved to the new
        dependency website_partnership, keep their values
        """
        stored = self.env["ir.config_parameter"].get_str(
            "openupgrade_test_website_crm_partner_assign.ids"
        )
        self.assertTrue(stored, "test data missing")
        published_id, hidden_id = (int(x) for x in stored.split(","))
        self.assertEqual(
            self.env["ir.module.module"]
            .search([("name", "=", "website_partnership")])
            .state,
            "installed",
        )
        Grade = self.env["res.partner.grade"]
        published = Grade.browse(published_id)
        hidden = Grade.browse(hidden_id)
        self.assertTrue(published.is_published)
        self.assertFalse(hidden.is_published)
        # published_date of website_partnership: creation date if published
        self.assertEqual(published.published_date, published.create_date)
        self.assertFalse(hidden.published_date)
