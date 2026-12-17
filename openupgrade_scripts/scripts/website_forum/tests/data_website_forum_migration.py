env = locals().get("env")
ICP = env["ir.config_parameter"]
KEY = "openupgrade_test_website_forum.ids"
if not ICP.get_param(KEY):
    post = env["forum.post"].search([("parent_id", "=", False)], limit=1)
    tag = env["forum.tag"].search([], limit=1)
    if not post or not tag:
        # without demo data
        forum = env["forum.forum"].search([], limit=1) or env["forum.forum"].create(
            {"name": "OU20 forum"}
        )
        tag = tag or env["forum.tag"].create({"name": "ou20", "forum_id": forum.id})
        post = post or env["forum.post"].create(
            {
                "forum_id": forum.id,
                "name": "OU20 question",
                "content": "<p>OU20 question</p>",
                "tag_ids": [(6, 0, tag.ids)],
            }
        )
    partner = env["res.partner"].create({"name": "OU20 forum follower"})
    comment = post.message_post(
        body="<p>OU20 comment</p>",
        message_type="comment",
        subtype_xmlid="mail.mt_comment",
    )
    note = post.message_post(
        body="<p>OU20 internal note</p>",
        message_type="comment",
        subtype_xmlid="mail.mt_note",
    )
    post.message_subscribe(partner_ids=partner.ids)
    tag.message_subscribe(partner_ids=partner.ids)
    env.flush_all()
    env.cr.execute(
        "UPDATE forum_post SET write_date = '2025-04-04 12:00:00' WHERE id = %s",
        (post.id,),
    )
    ICP.set_param(
        KEY,
        f"{post.id},{tag.id},{partner.id},{comment.id},{note.id},"
        f"{comment.create_uid.id}",
    )
env.cr.commit()
