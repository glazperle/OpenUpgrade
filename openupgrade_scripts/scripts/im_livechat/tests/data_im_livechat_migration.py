from odoo import Command

env = locals().get("env")
operator = env.ref("base.user_admin")
livechat = env["im_livechat.channel"].create(
    {"name": "OU20 live chat", "user_ids": [Command.set(operator.ids)]}
)


def session(name):
    return env["discuss.channel"].create(
        {
            "name": name,
            "channel_type": "livechat",
            "livechat_channel_id": livechat.id,
            "livechat_operator_id": operator.partner_id.id,
            "channel_member_ids": [
                Command.create({"partner_id": operator.partner_id.id})
            ],
        }
    )


rated = session("OU20 rated")
env["rating.rating"].create(
    {
        "res_model_id": env["ir.model"]._get_id("discuss.channel"),
        "res_id": rated.id,
        "rated_partner_id": operator.partner_id.id,
        "rating": 3,
        "consumed": True,
    }
)
# a session of a version before 19.0: no member history, rated by the visitor
legacy = session("OU20 legacy")
env["rating.rating"].create(
    {
        "res_model_id": env["ir.model"]._get_id("discuss.channel"),
        "res_id": legacy.id,
        "rated_partner_id": operator.partner_id.id,
        "rating": 5,
        "consumed": True,
    }
)
# a chatbot session before 19.0, forwarded to a person
bot_legacy = session("OU20 bot legacy")
bot_legacy.chatbot_current_step_id = env.ref(
    "im_livechat.chatbot_script_welcome_bot"
).script_step_ids[:1]
waiting = session("OU20 waiting")
need_help = session("OU20 need help")
env.cr.commit()
env.cr.execute(
    """
    DELETE FROM im_livechat_channel_member_history WHERE channel_id IN %(ids)s;
    DELETE FROM im_livechat_channel_member_history_discuss_channel_agent_rel
    WHERE discuss_channel_id IN %(ids)s;
    DELETE FROM im_livechat_channel_member_history_discuss_channel_bot_rel
    WHERE discuss_channel_id IN %(ids)s;
    """,
    {"ids": tuple((legacy + bot_legacy).ids)},
)
env.cr.execute(
    "UPDATE discuss_channel SET livechat_status='waiting' WHERE id=%s", (waiting.id,)
)
env.cr.execute(
    """
    UPDATE discuss_channel
    SET livechat_status='need_help', write_date='2026-01-15 10:00:00'
    WHERE id=%s
    """,
    (need_help.id,),
)
env["ir.filters"].create(
    [
        {
            "name": f"OU20 livechat {number}",
            "model_id": "im_livechat.report.channel",
            "user_ids": False,
            "domain": domain,
            "context": context,
        }
        for number, (domain, context) in enumerate(
            (
                ("[('rating_text', '=', 'Happy')]", "{'group_by': ['rating_text']}"),
                (
                    "['|', ('rating', '>=', 3), ('rating', '!=', 5)]",
                    (
                        "{'pivot_measures': ['__count', 'rating'], "
                        "'graph_measure': 'rating'}"
                    ),
                ),
            )
        )
    ]
)
env.cr.commit()
