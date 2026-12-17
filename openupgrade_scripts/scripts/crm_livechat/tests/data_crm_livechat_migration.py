from odoo import Command

env = locals().get("env")
script = env["chatbot.script"].create(
    {
        "title": "OU20 lead bot",
        "script_step_ids": [
            Command.create({"step_type": "text", "message": "Hello", "sequence": 1}),
            Command.create(
                {
                    "step_type": "question_selection",
                    "message": "What do you need?",
                    "sequence": 2,
                    "answer_ids": [
                        Command.create({"name": "A quote"}),
                        Command.create({"name": "Nothing"}),
                    ],
                }
            ),
        ],
    }
)
question = script.script_step_ids.filtered(lambda s: s.sequence == 2)
quote = question.answer_ids.filtered(lambda a: a.name == "A quote")
expertise = env["im_livechat.expertise"].create({"name": "OU20 sales"})
combined, _nobody = env["chatbot.script.step"].create(
    [
        {
            "chatbot_script_id": script.id,
            "step_type": "create_lead_and_forward",
            "message": "Let me find a salesperson",
            "sequence": 3,
            "triggering_answer_ids": [Command.set(quote.ids)],
            "operator_expertise_ids": [Command.set(expertise.ids)],
        },
        {
            "chatbot_script_id": script.id,
            "step_type": "text",
            "message": "Nobody is available",
            "sequence": 4,
            "triggering_answer_ids": [Command.set(quote.ids)],
        },
    ]
)
# a session forwarded by the combined step
env["discuss.channel"].create(
    {
        "name": "OU20 forwarded",
        "channel_type": "livechat",
        "livechat_operator_id": env.ref("base.user_admin").partner_id.id,
        "chatbot_current_step_id": combined.id,
    }
)
env.cr.commit()
