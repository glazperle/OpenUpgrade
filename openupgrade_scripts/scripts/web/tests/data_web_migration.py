env = locals().get("env")
Company = env["res.company"]
for name, layout in (
    ("OU20 boxed layout company", "web.external_layout_boxed"),
    ("OU20 wave layout company", "web.external_layout_wave"),
):
    if not Company.search_count([("name", "=", name)]):
        Company.create({"name": name, "external_report_layout_id": env.ref(layout).id})
env.cr.commit()
