env = locals().get("env")
ICP = env["ir.config_parameter"]


def published_pair(model):
    """A published and an unpublished record of the model."""
    Model = env[model].with_context(active_test=False)
    published = Model.search([("is_published", "=", True)], limit=1)
    hidden = Model.search([("is_published", "=", False)], limit=1)
    # without demo data
    for _i in range(2 - len(Model.search([], limit=2))):
        Model.create({"name": f"OU20 {model}"})
        published = published or Model.search([("is_published", "=", True)], limit=1)
        hidden = hidden or Model.search([("is_published", "=", False)], limit=1)
    if not published:
        published = Model.search([("id", "!=", hidden.id)], limit=1)
        published.is_published = True
    if not hidden:
        hidden = Model.search([("id", "!=", published.id)], limit=1)
        hidden.is_published = False
    return f"{model}:{published.id}:{hidden.id}"


KEY = "openupgrade_test_website_slides.ids"
if not ICP.get_param(KEY):
    channel = env["slide.channel"].search([("slide_ids", "!=", False)], limit=1)
    if not channel:
        # without demo data
        channel = env["slide.channel"].create({"name": "OU20 course"})
        env["slide.slide"].create(
            {
                "name": "OU20 lesson",
                "channel_id": channel.id,
                "slide_category": "article",
                "html_content": "<p>OU20</p>",
                "is_published": True,
            }
        )
    slide = channel.slide_ids.filtered(lambda s: not s.is_category)[:1]
    done = env["res.partner"].create({"name": "OU20 attendee done"})
    ongoing = env["res.partner"].create({"name": "OU20 attendee ongoing"})
    channel._action_add_members(done | ongoing)
    env["slide.slide.partner"].create(
        {"slide_id": slide.id, "partner_id": done.id, "completed": True}
    )
    website = env.ref("website.default_website")
    website.website_slide_google_app_key = "OU20-app-key"
    env.flush_all()
    env.cr.execute(
        """
        UPDATE slide_slide_partner SET write_date = '2025-03-01 10:00:00'
        WHERE slide_id = %s AND partner_id = %s
        """,
        (slide.id, done.id),
    )
    env.cr.execute(
        """
        UPDATE slide_channel_partner SET member_status = 'completed'
        WHERE channel_id = %s AND partner_id = %s
        """,
        (channel.id, done.id),
    )
    env.cr.execute(
        "UPDATE slide_slide SET date_published = '2025-02-01 09:00:00' WHERE id = %s",
        (slide.id,),
    )
    ICP.set_param(KEY, f"{channel.id},{slide.id},{done.id},{ongoing.id}")
KEY_PUBLISHED = "openupgrade_test_website_slides.published"
if not ICP.get_param(KEY_PUBLISHED):
    # one published and one unpublished record per model
    pairs = []
    pairs.append(published_pair("slide.channel"))
    pairs.append(published_pair("slide.channel.tag.group"))
    ICP.set_param(KEY_PUBLISHED, ";".join(pairs))
env.cr.commit()
