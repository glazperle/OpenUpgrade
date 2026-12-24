from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestMarketingCardMigration(TransactionCase):
    def _campaign(self, name):
        return self.env["card.campaign"].search([("name", "=", name)])

    def test_card_language(self):
        """
        Test that the cards and mailings of a campaign get the language of its
        responsible, else of its creator
        """
        campaign = self._campaign("OU20 card campaign responsible")
        cards = self.env["card.card"].search([("campaign_id", "=", campaign.id)])
        self.assertEqual(len(cards), 2)
        self.assertEqual(set(cards.mapped("lang")), {"fr_FR"})
        mailing = self.env["mailing.mailing"].search(
            [("subject", "=", "OU20 card mailing")]
        )
        self.assertEqual(mailing.card_lang, "fr_FR")
        default = self._campaign("OU20 card campaign default")
        cards = self.env["card.card"].search([("campaign_id", "=", default.id)])
        self.assertEqual(set(cards.mapped("lang")), {default.create_uid.lang})
        self.assertFalse(self.env["card.card"].search_count([("lang", "=", False)]))

    def test_translatable_content(self):
        """Test that the texts of a campaign are kept as translatable values"""
        campaign = self._campaign("OU20 card campaign responsible")
        self.assertEqual(campaign.content_header, "OU20 card header")
        self.assertEqual(
            campaign.with_context(lang="fr_FR").content_header, "OU20 card header"
        )

    def test_image_preview(self):
        """Test that the preview image of a campaign is stored as plain content"""
        campaign = self._campaign("OU20 card campaign responsible")
        self.env.cr.execute(
            "SELECT image_preview FROM card_campaign WHERE id=%s", (campaign.id,)
        )
        self.assertTrue(bytes(self.env.cr.fetchone()[0]).startswith(b"\x89PNG"))
