from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestSurveyMigration(TransactionCase):
    def test_certification_report_layout(self):
        """
        Test that the colored v19 certificate layouts become the same design in the
        company colors
        """
        surveys = self.env["survey.survey"].search(
            [("title", "like", "OU20 certification")]
        )
        layouts = {
            survey.title: survey.certification_report_layout for survey in surveys
        }
        self.assertEqual(
            layouts,
            {
                "OU20 certification modern_gold": "modern_company",
                "OU20 certification classic_blue": "classic-1_company",
            },
        )
        self.assertFalse(
            self.env["survey.survey"].search_count(
                [("certification_report_layout", "=", False)]
            )
        )

    def test_digest(self):
        """Test that the default digest shows the survey figures"""
        digest = self.env.ref("digest.digest_digest_default")
        self.assertTrue(digest.kpi_nbr_of_answers)
        self.assertTrue(digest.kpi_nbr_of_certified_participants)
