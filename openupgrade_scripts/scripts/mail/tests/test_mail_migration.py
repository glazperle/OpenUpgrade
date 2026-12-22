from odoo.tests import TransactionCase, tagged

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestMailMigration(TransactionCase):
    def test_channel_owner(self):
        """
        Test that channels are assigned owners
        """
        test_channel = self.env["discuss.channel"].search(
            [("name", "=", "OpenUpgrade v20 test channel")]
        )
        self.assertEqual(
            test_channel.channel_member_ids.filtered(
                lambda x: x.partner_id.user_ids.login == "test_user_v19"
            ).channel_role,
            "owner",
        )

    def _chats(self, name):
        return (
            self.env["discuss.channel"]
            .with_context(active_test=False)
            .search([("name", "=like", name)], order="id")
        )

    def test_duplicate_chats_merged(self):
        """
        Test that chats with the same members are merged into the one with the most
        messages, and that member_indices is filled like v20 computes it
        """
        partner_a = self.env["res.partner"].search(
            [("name", "=", "OU20 chat partner A")]
        )
        partner_b = self.env["res.partner"].search(
            [("name", "=", "OU20 chat partner B")]
        )
        guest = self.env["mail.guest"].search([("name", "=", "OU20 chat guest")])
        chat = self._chats("OU20 dup chat %")
        self.assertEqual(chat.mapped("name"), ["OU20 dup chat 2"])
        self.assertEqual(chat.channel_type, "chat")
        self.assertEqual(
            chat.member_indices,
            ",".join(f"p{pid}" for pid in sorted((partner_a | partner_b).ids)),
        )
        self.assertEqual(
            chat.member_indices,
            chat._member_indices(chat.channel_member_ids.partner_id, guest.browse()),
        )
        self.assertEqual(len(chat.channel_member_ids), 2)
        messages = self.env["mail.message"].search(
            [("model", "=", "discuss.channel"), ("body", "like", "OU20 dup message")]
        )
        self.assertEqual(len(messages), 4)
        self.assertEqual(set(messages.mapped("res_id")), {chat.id})
        attachment = self.env["ir.attachment"].search(
            [("name", "=", "ou20-dup-chat.txt")]
        )
        self.assertEqual(
            (attachment.res_model, attachment.res_id), ("discuss.channel", chat.id)
        )
        member_a = chat.channel_member_ids.filtered(
            lambda member: member.partner_id == partner_a
        )
        self.assertEqual(member_a.seen_message_id, messages.sorted("id")[-1])

    def test_duplicate_chats_with_guest_merged(self):
        """
        Test that guests count for the member combination
        """
        partner_a = self.env["res.partner"].search(
            [("name", "=", "OU20 chat partner A")]
        )
        partner_b = self.env["res.partner"].search(
            [("name", "=", "OU20 chat partner B")]
        )
        guest = self.env["mail.guest"].search([("name", "=", "OU20 chat guest")])
        chat = self._chats("OU20 guest chat %")
        self.assertEqual(chat.mapped("name"), ["OU20 guest chat 1"])
        self.assertEqual(chat.member_indices, f"p{partner_a.id},g{guest.id}")
        single = self._chats("OU20 single chat")
        self.assertEqual(single.member_indices, f"p{partner_b.id},g{guest.id}")

    def test_chat_without_members(self):
        """
        Test that a chat without members keeps its messages as a group
        """
        chat = self._chats("OU20 empty chat")
        self.assertEqual(chat.channel_type, "group")
        self.assertFalse(chat.member_indices)
        self.assertEqual(
            self.env["mail.message"].search_count(
                [
                    ("model", "=", "discuss.channel"),
                    ("res_id", "=", chat.id),
                    ("body", "like", "OU20 empty chat message"),
                ]
            ),
            1,
        )

    def test_chat_with_deleted_member(self):
        """
        Test that a chat whose other member is gone is not merged into the self chat
        """
        partner_b = self.env["res.partner"].search(
            [("name", "=", "OU20 chat partner B")]
        )
        orphan = self._chats("OU20 orphan chat")
        self.assertEqual(orphan.channel_type, "group")
        self.assertFalse(orphan.member_indices)
        self_chat = self._chats("OU20 self chat")
        self.assertEqual(self_chat.channel_type, "chat")
        self.assertEqual(self_chat.member_indices, f"p{partner_b.id}")
        self.assertEqual(
            self.env["mail.message"].search_count(
                [
                    ("model", "=", "discuss.channel"),
                    ("res_id", "=", orphan.id),
                    ("body", "like", "OU20 orphan message"),
                ]
            ),
            1,
        )

    def test_discuss_menu_groups(self):
        """
        Test that the Discuss menu loses the v19 group base.group_user and keeps the
        v20 group and groups added by hand
        """
        menu = self.env.ref("mail.menu_root_discuss")
        self.assertNotIn(self.env.ref("base.group_user"), menu.group_ids)
        self.assertIn(self.env.ref("base.group_user_regular"), menu.group_ids)
        self.assertIn(self.env.ref("base.group_erp_manager"), menu.group_ids)


@openupgrade_test
@tagged("-at_install", "post_install")
class TestMailEndMigration(TransactionCase):
    """The end-migration runs after all modules are loaded"""

    def test_template_code(self):
        """
        Test that renamed fields and removed methods are replaced in templates
        written by a person, and that they still render
        """
        template = self.env["mail.template"].search(
            [("name", "=", "OU20 bank template")]
        )
        partner = self.env["res.partner"].search([("name", "=", "OU20 bank partner")])
        subject = template._render_field("subject", partner.ids)[partner.id]
        self.assertEqual(subject, "OU20 0001")
        body = str(template._render_field("body_html", partner.ids)[partner.id])
        self.assertIn("acc_number and get_param stay in texts", body)
        self.assertIn(">OU20 0001<", body)
        self.assertIn(">7<", body)
