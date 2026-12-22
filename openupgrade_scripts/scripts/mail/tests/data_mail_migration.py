from odoo import Command

env = locals().get("env")
test_user = env["res.users"].search([("login", "=", "test_user_v19")])
env["discuss.channel"].with_user(test_user).create(
    {
        "name": "OpenUpgrade v20 test channel",
    }
)

# duplicate chats: v20 has a unique index on the member combination of chats
partner_a, partner_b = env["res.partner"].create(
    [{"name": "OU20 chat partner A"}, {"name": "OU20 chat partner B"}]
)
guest = env["mail.guest"].create({"name": "OU20 chat guest"})


def create_chat(name, members):
    # install_mode keeps the current user out of the chat
    return (
        env["discuss.channel"]
        .with_context(install_mode=True)
        .create(
            {
                "name": name,
                "channel_type": "chat",
                "channel_member_ids": [Command.create(member) for member in members],
            }
        )
    )


partner_members = [{"partner_id": partner_a.id}, {"partner_id": partner_b.id}]
dup_chat_1 = create_chat("OU20 dup chat 1", partner_members)
dup_chat_2 = create_chat("OU20 dup chat 2", partner_members)
dup_chat_3 = create_chat("OU20 dup chat 3", partner_members)
attachment = env["ir.attachment"].create(
    {
        "name": "ou20-dup-chat.txt",
        "raw": b"OU20",
        "res_model": "discuss.channel",
        "res_id": dup_chat_1.id,
    }
)
dup_chat_1.message_post(
    body="OU20 dup message 1",
    message_type="comment",
    attachment_ids=attachment.ids,
)
for i in range(2, 5):
    last_message = dup_chat_2.message_post(
        body=f"OU20 dup message {i}", message_type="comment"
    )
# partner A has read more in a duplicate than in the chat that survives
dup_chat_3.channel_member_ids.filtered(
    lambda member: member.partner_id == partner_a
).seen_message_id = last_message
guest_members = [{"partner_id": partner_a.id}, {"guest_id": guest.id}]
create_chat("OU20 guest chat 1", guest_members)
create_chat("OU20 guest chat 2", guest_members)
create_chat("OU20 single chat", [{"partner_id": partner_b.id}, {"guest_id": guest.id}])
empty_chat = create_chat("OU20 empty chat", [{"partner_id": partner_b.id}])
empty_chat.message_post(body="OU20 empty chat message", message_type="comment")
empty_chat.channel_member_ids.unlink()
# a chat of partner B with a partner that is deleted later, and B's self chat
gone = env["res.partner"].create({"name": "OU20 gone partner"})
orphan_chat = create_chat(
    "OU20 orphan chat", [{"partner_id": partner_b.id}, {"partner_id": gone.id}]
)
orphan_chat.message_post(
    body="OU20 orphan message", message_type="comment", author_id=gone.id
)
create_chat("OU20 self chat", [{"partner_id": partner_b.id}])
env.cr.execute("DELETE FROM res_partner WHERE id=%s", (gone.id,))
# a group added by hand to the Discuss menu stays, the v19 group goes
env.ref("mail.menu_root_discuss").group_ids = [
    (4, env.ref("base.group_erp_manager").id)
]
# a template written by a person, with code v20 does not know any more
env["mail.template"].create(
    {
        "name": "OU20 bank template",
        "model_id": env["ir.model"]._get_id("res.partner"),
        "subject": "{{ object.bank_ids[:1].acc_number }}",
        "body_html": """
            <p>acc_number and get_param stay in texts</p>
            <p t-out="object.bank_ids[:1].acc_number"/>
            <t t-set="params" t-value="object.env['ir.config_parameter'].sudo()"/>
            <p t-out="params.get_param('ou20.none', 7)"/>
        """,
    }
)
env["res.partner"].create(
    {
        "name": "OU20 bank partner",
        "bank_ids": [Command.create({"acc_number": "OU20 0001"})],
    }
)

env.cr.commit()
