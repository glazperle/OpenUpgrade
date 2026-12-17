env = locals().get("env")
program = env["loyalty.program"].create(
    {"name": "OU20 loyalty", "program_type": "loyalty", "trigger": "auto"}
)
partner = env["res.partner"].create({"name": "OU20 customer"})
History = env["loyalty.history"]
# card: (stored points, [(issued, used), ...])
cards = {
    "OU20-BOTH": (45, [(30, 0), (20, 5)]),
    "OU20-NOHIST": (100, []),
    "OU20-LESS": (10, [(20, 0)]),
    "OU20-NEG": (6, [(10, 0), (-4, 0)]),
}
for code, (points, lines) in cards.items():
    card = env["loyalty.card"].create(
        {"program_id": program.id, "partner_id": partner.id, "code": code}
    )
    for issued, used in lines:
        History.create(
            {
                "card_id": card.id,
                "description": f"OU20 order {code}",
                "issued": issued,
                "used": used,
            }
        )
    env.cr.execute("UPDATE loyalty_card SET points=%s WHERE id=%s", (points, card.id))
env.cr.commit()
