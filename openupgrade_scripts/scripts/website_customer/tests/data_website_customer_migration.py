env = locals().get("env")
ICP = env["ir.config_parameter"]
KEY = "openupgrade_test_website_customer.published"
if not ICP.get_param(KEY):
    Tag = env["res.partner.tag"]
    published = Tag.create({"name": "OU20 tag published", "is_published": True})
    hidden = Tag.create({"name": "OU20 tag hidden", "is_published": False})
    ICP.set_param(KEY, f"res.partner.tag:{published.id}:{hidden.id}")
env.cr.commit()
