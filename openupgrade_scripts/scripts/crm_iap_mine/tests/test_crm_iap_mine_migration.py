from unittest import SkipTest

from odoo.tests import TransactionCase, tagged

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestCrmIapMineMigration(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        if not cls.env["crm.iap.lead.mining.request"].search(
            [("name", "=", "OU20 mining request")]
        ):
            raise SkipTest("crm_iap_mine was installed during the migration")

    def test_industries(self):
        """
        Test that industries whose name v20 keeps stay on the requests as v20
        industries, the other v19 industries are gone and reused XML IDs point
        to v20 industries
        """
        Industry = self.env["crm.iap.lead.industry"]
        request = self.env["crm.iap.lead.mining.request"].search(
            [("name", "=", "OU20 mining request")]
        )
        real_estate = self.env.ref("crm_iap_mine.crm_iap_mine_industry_65")
        chemicals = self.env.ref("crm_iap_mine.crm_iap_mine_industry_28")
        self.assertEqual(request.industry_ids, real_estate | chemicals)
        self.assertEqual(real_estate.sic_group, 65)
        self.assertEqual(
            real_estate.division_id,
            self.env.ref("crm_iap_mine.crm_iap_mine_division_h"),
        )
        self.assertEqual(chemicals.sic_group, 28)
        self.assertEqual(Industry.search_count([("name", "=", "Chemicals")]), 1)
        metal = self.env.ref("crm_iap_mine.crm_iap_mine_industry_33")
        self.assertEqual(metal.name, "Primary Metal Industries")
        self.assertFalse(
            Industry.search(
                [("name", "in", ["Consumer Staples", "Media", "OU20 industry"])]
            )
        )
        self.env.cr.execute(
            "SELECT count(*) FROM crm_iap_lead_industry WHERE sic_group IS NULL"
        )
        self.assertEqual(self.env.cr.fetchone()[0], 0)


@tagged("-at_install", "post_install")
@openupgrade_test
class TestCrmIapMineMigrationPostInstall(TransactionCase):
    def test_reveal_rules(self):
        """
        Test that lead generation rules whose industries are all gone are
        archived instead of matching every industry
        """
        if "crm.reveal.rule" not in self.env:
            self.skipTest("website_crm_iap_reveal is not installed")
        Rule = self.env["crm.reveal.rule"].with_context(active_test=False)
        media_rule = Rule.search([("name", "=", "OU20 media rule")])
        mixed_rule = Rule.search([("name", "=", "OU20 mixed rule")])
        open_rule = Rule.search([("name", "=", "OU20 open rule")])
        self.assertFalse(media_rule.active)
        self.assertFalse(media_rule.industry_tag_ids)
        self.assertTrue(mixed_rule.active)
        self.assertEqual(
            mixed_rule.industry_tag_ids,
            self.env.ref("crm_iap_mine.crm_iap_mine_industry_28"),
        )
        self.assertTrue(open_rule.active)

    def test_not_null(self):
        """
        Test that the new required columns are NOT NULL once the constraints
        are finalized
        """
        self.env.cr.execute(
            """
            SELECT attname FROM pg_attribute
            WHERE attrelid = 'crm_iap_lead_industry'::regclass
                AND attname IN ('division_id', 'sic_group')
                AND attnotnull
            ORDER BY attname
            """
        )
        self.assertEqual(
            [row[0] for row in self.env.cr.fetchall()], ["division_id", "sic_group"]
        )
