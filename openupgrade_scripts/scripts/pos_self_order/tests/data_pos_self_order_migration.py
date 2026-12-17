env = locals().get("env")
env["pos.preset"].create(
    {"name": "OU20 pos_self_order delivery", "service_at": "delivery"}
)
env.cr.commit()
