env = locals().get("env")
plan = env["mail.activity.plan"].create(
    {"name": "OU20 plan", "res_model": "hr.employee"}
)
env["mail.activity.plan.template"].create(
    {
        "plan_id": plan.id,
        "summary": "OU20 return the car",
        "responsible_type": "fleet_manager",
        "activity_type_id": env.ref("mail.mail_activity_data_todo").id,
    }
)
env.cr.commit()
