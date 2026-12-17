env = locals().get("env")
Supplier = env["lunch.supplier"]
for name, hours, moment in (
    ("OU20 morning", 10.5, "am"),
    ("OU20 afternoon", 3.25, "pm"),
    ("OU20 midnight", 12.0, "pm"),
):
    partner = env["res.partner"].create({"name": name})
    Supplier.create(
        {
            "partner_id": partner.id,
            "send_by": "mail",
            "automatic_email_time": hours,
            "moment": moment,
        }
    )
env["lunch.alert"].create(
    {
        "name": "OU20 alert",
        "message": "<p>Lunch</p>",
        "mode": "chat",
        "notification_time": 1.5,
        "notification_moment": "pm",
    }
)
env.cr.commit()
