from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestSurveyCrmMigration(TransactionCase):
    def test_survey_leads(self):
        """Test that a survey still counts and shows the leads it created"""
        survey = self.env["survey.survey"].search([("title", "=", "OU20 lead survey")])
        lead = self.env["crm.lead"].search([("name", "=", "OU20 survey lead")])
        self.assertEqual(lead.utm_reference, survey)
        self.assertEqual(survey.lead_count, 1)
        action = survey.action_survey_see_leads()
        self.assertEqual(self.env["crm.lead"].search(action["domain"]), lead)
        other = self.env["crm.lead"].search([("name", "=", "OU20 other lead")])
        self.assertFalse(other.utm_reference)
