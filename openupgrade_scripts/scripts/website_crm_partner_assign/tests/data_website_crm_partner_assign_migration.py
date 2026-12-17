env = locals().get("env")
ICP = env["ir.config_parameter"]
KEY = "openupgrade_test_website_crm_partner_assign.ids"
if not ICP.get_param(KEY):
    Grade = env["res.partner.grade"]
    published = Grade.create({"name": "OU20 grade published", "is_published": True})
    hidden = Grade.create({"name": "OU20 grade hidden", "is_published": False})
    ICP.set_param(KEY, f"{published.id},{hidden.id}")
env.cr.commit()
