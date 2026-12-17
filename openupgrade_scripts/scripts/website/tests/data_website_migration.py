from datetime import timedelta

from odoo import fields

env = locals().get("env")
ICP = env["ir.config_parameter"]
KEY = "openupgrade_test_website.ids"
if not ICP.get_param(KEY):
    website = env["website"].search([], order="id", limit=1)
    # a menu without page, its url is kept as manual url
    menu = env["website.menu"].create(
        {
            "name": "OU20 external",
            "url": "https://example.com/ou20",
            "website_id": website.id,
            "parent_id": website.menu_id.id,
        }
    )
    # a link of the website that its company lacks
    env.flush_all()
    env.cr.execute(
        "UPDATE res_company SET social_github = NULL WHERE id = %s",
        (website.company_id.id,),
    )
    env.cr.execute(
        "UPDATE website SET social_github = 'https://github.com/ou20' WHERE id = %s",
        (website.id,),
    )
    # a link of the website that differs from the one of its company
    env.cr.execute(
        "UPDATE res_company SET social_twitter = 'https://x.com/ou20-company'"
        " WHERE id = %s",
        (website.company_id.id,),
    )
    env.cr.execute(
        "UPDATE website SET social_twitter = 'https://x.com/ou20-website'"
        " WHERE id = %s",
        (website.id,),
    )
    env.invalidate_all()
    now = fields.Datetime.now().replace(microsecond=0)
    pages = env["website.page"]
    for name, delta in (("later", 30), ("earlier", -10)):
        pages |= pages.create(
            {
                "name": f"OU20 {name}",
                "type": "qweb",
                "key": f"website.ou20_{name}",
                "arch": f'<t t-name="website.ou20_{name}"><div>{name}</div></t>',
                "url": f"/ou20-{name}",
                "website_id": website.id,
                "is_published": True,
                "date_publish": now + timedelta(days=delta),
            }
        )
    # a website specific view that still uses t-esc
    view = env["ir.ui.view"].create(
        {
            "name": "OU20 t-esc",
            "type": "qweb",
            "key": "website.ou20_tesc",
            "website_id": website.id,
            # and links to the social route v20 no longer has
            "arch": '<t t-name="website.ou20_tesc"><span t-esc="1 + 1"/>'
            '<a href="/website/social/github">GitHub</a></t>',
        }
    )
    # the cookies bar creates the page /cookie-policy
    website.cookies_bar = True
    ICP.set_param(
        KEY,
        ",".join(str(i) for i in (website.id, menu.id, *pages.ids, view.id)),
    )
    ICP.set_param("openupgrade_test_website.now", fields.Datetime.to_string(now))
env.cr.commit()
