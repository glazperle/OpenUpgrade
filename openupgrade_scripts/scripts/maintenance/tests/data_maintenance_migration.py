import base64

env = locals().get("env")
admin = env.ref("base.user_admin")
technician = env["res.users"].create(
    {
        "name": "OU20 technician",
        "login": "ou20_technician",
        "group_ids": [(6, 0, env.ref("base.group_user").ids)],
    }
)
team = env["maintenance.team"].create({"name": "OU20 team"})
repaired = env["maintenance.stage"].create(
    {"name": "OU20 repaired", "sequence": 90, "done": True}
)
# the technician of the equipment is not the one of the requests
equipment = env["maintenance.equipment"].create(
    {
        "name": "OU20 printer",
        "technician_user_id": admin.id,
        "maintenance_team_id": team.id,
    }
)
Request = env["maintenance.request"]


def request(name, **vals):
    return Request.create(
        {
            "name": f"OU20 {name}",
            "equipment_id": equipment.id,
            "maintenance_team_id": team.id,
            "user_id": technician.id,
            **vals,
        }
    )


request("normal")
request("blocked", kanban_state="blocked")
request("ready", kanban_state="done")
request("repaired", stage_id=repaired.id)
request("cancelled", archive=True)
request("no technician").user_id = False
request(
    "slide",
    instruction_type="google_slide",
    instruction_google_slide="https://example.com/slides?a=1&b=2",
)
request(
    "script",
    instruction_type="google_slide",
    instruction_google_slide="javascript:alert(1)",
)
request(
    "pdf",
    instruction_type="pdf",
    instruction_pdf=base64.b64encode(b"%PDF-1.4 OU20"),
)
env.cr.commit()
