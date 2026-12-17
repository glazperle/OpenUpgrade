from datetime import timedelta

from odoo import fields

env = locals().get("env")
ICP = env["ir.config_parameter"]


def _event():
    """An event, created if the database has none (no demo data)."""
    now = fields.Datetime.now()
    return env["event.event"].search([], limit=1) or env["event.event"].create(
        {
            "name": "OU20 event",
            "date_begin": now + timedelta(days=10),
            "date_end": now + timedelta(days=11),
        }
    )


def _new(model):
    """A track, for databases without demo data."""
    return env[model].create({"name": "OU20 track", "event_id": _event().id})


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


KEY_PUBLISHED = "openupgrade_test_website_event_track.published"
if not ICP.get_param(KEY_PUBLISHED):
    # one published and one unpublished record per model
    pairs = []
    pairs.append(published_pair("event.track"))
    ICP.set_param(KEY_PUBLISHED, ";".join(pairs))
env.cr.commit()
