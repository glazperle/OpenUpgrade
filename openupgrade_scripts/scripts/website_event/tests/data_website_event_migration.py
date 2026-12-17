from datetime import timedelta

from odoo import fields

env = locals().get("env")
ICP = env["ir.config_parameter"]


def _new(model):
    """A record of the model, for databases without demo data."""
    if model == "event.event":
        return env[model].create(
            {
                "name": "OU20 event",
                "date_begin": fields.Datetime.now() + timedelta(days=10),
                "date_end": fields.Datetime.now() + timedelta(days=11),
            }
        )
    if model == "event.tag.category":
        return env[model].create({"name": "OU20 category"})
    category = env["event.tag.category"].search([], limit=1) or _new(
        "event.tag.category"
    )
    return env[model].create({"name": "OU20 tag", "category_id": category.id})


def published_pair(model):
    """A published and an unpublished record of the model."""
    Model = env[model].with_context(active_test=False)
    for _i in range(2 - Model.search_count([])):
        _new(model)
    published = Model.search([("is_published", "=", True)], limit=1)
    hidden = Model.search([("is_published", "=", False)], limit=1)
    if not published:
        published = Model.search([("id", "!=", hidden.id)], limit=1)
        published.is_published = True
    if not hidden:
        hidden = Model.search([("id", "!=", published.id)], limit=1)
        hidden.is_published = False
    return f"{model}:{published.id}:{hidden.id}"


KEY_PUBLISHED = "openupgrade_test_website_event.published"
if not ICP.get_param(KEY_PUBLISHED):
    # one published and one unpublished record per model
    pairs = []
    pairs.append(published_pair("event.event"))
    pairs.append(published_pair("event.tag"))
    pairs.append(published_pair("event.tag.category"))
    ICP.set_param(KEY_PUBLISHED, ";".join(pairs))
env.cr.commit()
