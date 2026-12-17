from datetime import timedelta

from odoo import fields

env = locals().get("env")
ICP = env["ir.config_parameter"]
KEY = "openupgrade_test_website_blog.ids"
if not ICP.get_param(KEY):
    Post = env["blog.post"]
    blog = env["blog.blog"].search([], limit=1)
    # published at creation: no published_date, shown with its creation date
    created = Post.create(
        {"name": "OU20 published at creation", "blog_id": blog.id, "is_published": True}
    )
    # published with a future date: scheduled
    scheduled = Post.create({"name": "OU20 scheduled", "blog_id": blog.id})
    scheduled.write(
        {
            "is_published": True,
            "published_date": fields.Datetime.now() + timedelta(days=30),
        }
    )
    # cover and content with images of the module, jpg in v19
    created.write(
        {
            "cover_properties": '{"background-image": '
            '"url(\'/website_blog/static/src/img/cover_3.jpg\')", "opacity": "0.2"}',
            "content": "<p><img"
            ' src="/website_blog/static/src/img/content_1_1.jpg"/></p>',
        }
    )
    env.flush_all()
    ICP.set_param(
        KEY,
        f"{created.id},{scheduled.id},{created.post_date.replace(microsecond=0)},"
        f"{scheduled.published_date}",
    )
# a website designer, who manages the blogs in v19
if not env["res.users"].search([("login", "=", "ou20_blog_designer")]):
    env["res.users"].with_context(no_reset_password=True).create(
        {
            "name": "OU20 blog designer",
            "login": "ou20_blog_designer",
            "group_ids": [(4, env.ref("website.group_website_designer").id)],
        }
    )
env.cr.commit()
