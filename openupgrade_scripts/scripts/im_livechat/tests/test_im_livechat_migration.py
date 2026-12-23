from odoo import fields
from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestImLivechatMigration(TransactionCase):
    def _session(self, name):
        return self.env["discuss.channel"].search(
            [("channel_type", "=", "livechat"), ("name", "=", name)]
        )

    def test_rating(self):
        """The last rating of a session is kept as selection, on the agent too"""
        rated = self._session("OU20 rated")
        self.assertEqual(rated.livechat_rating, "3")
        admin = self.env.ref("base.user_admin").partner_id
        history = rated.livechat_agent_history_ids.filtered(
            lambda h: h.partner_id == admin
        )
        self.assertEqual(history.rating, "3")
        self.assertFalse(self._session("OU20 waiting").livechat_rating)

    def test_operator_history(self):
        """A session without member history keeps its operator as agent"""
        legacy = self._session("OU20 legacy")
        admin = self.env.ref("base.user_admin").partner_id
        self.assertEqual(legacy.livechat_agent_partner_ids, admin)
        self.assertEqual(
            legacy.livechat_agent_history_ids.livechat_member_type, "agent"
        )
        self.assertEqual(legacy.livechat_agent_history_ids.rating, "5")
        member = legacy.channel_member_ids.filtered(lambda m: m.partner_id == admin)
        self.assertEqual(legacy.livechat_agent_history_ids.member_id, member)

    def test_bot_history(self):
        """The chatbot of a forwarded session before 19.0 is in its history"""
        bot_legacy = self._session("OU20 bot legacy")
        script = self.env.ref("im_livechat.chatbot_script_welcome_bot")
        self.assertEqual(
            bot_legacy.livechat_bot_partner_ids, script.operator_partner_id
        )
        self.assertEqual(bot_legacy.livechat_bot_history_ids.chatbot_script_id, script)
        self.assertEqual(
            bot_legacy.livechat_agent_partner_ids,
            self.env.ref("base.user_admin").partner_id,
        )

    def test_status(self):
        """'waiting' is in progress, looking for help starts at the last change"""
        self.assertEqual(self._session("OU20 waiting").livechat_status, "in_progress")
        need_help = self._session("OU20 need help")
        self.assertEqual(need_help.livechat_status, "need_help")
        self.assertEqual(
            need_help.livechat_looking_for_help_since_dt,
            fields.Datetime.to_datetime("2026-01-15 10:00:00"),
        )
        self.assertFalse(self._session("OU20 rated").livechat_looking_for_help_since_dt)

    def test_default_channel_name(self):
        """The default channel with its v19 name is called 'Support' now"""
        channel = self.env.ref("im_livechat.im_livechat_channel_data")
        self.assertEqual(channel.name, "Support")

    def test_report_filters(self):
        """Saved filters of the report use the rating as selection"""
        filters = self.env["ir.filters"].search(
            [("name", "like", "OU20 livechat")], order="name"
        )
        self.assertEqual(
            filters.mapped("domain"),
            [
                "[('rating', '=', '5')]",
                "['|', ('rating', 'in', ['3', '5']), ('rating', 'not in', ['5'])]",
            ],
        )
        self.assertEqual(
            filters.mapped("context"),
            [
                "{'group_by': ['rating']}",
                (
                    "{'pivot_measures': ['__count', 'rating_percentage'], "
                    "'graph_measure': 'rating_percentage'}"
                ),
            ],
        )
        for saved in filters:
            self.env[saved.model_id].search_count(saved._get_eval_domain())
