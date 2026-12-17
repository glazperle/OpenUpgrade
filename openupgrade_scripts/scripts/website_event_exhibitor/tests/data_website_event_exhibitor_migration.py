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
    """A sponsor, for databases without demo data."""
    sponsor_type = env["event.sponsor.type"].search([], limit=1) or env[
        "event.sponsor.type"
    ].create({"name": "OU20 sponsor type"})
    return env[model].create(
        {
            "event_id": _event().id,
            "partner_id": env["res.partner"].create({"name": "OU20 sponsor"}).id,
            "sponsor_type_id": sponsor_type.id,
        }
    )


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


KEY_PUBLISHED = "openupgrade_test_website_event_exhibitor.published"
if not ICP.get_param(KEY_PUBLISHED):
    # one published and one unpublished record per model
    pairs = []
    pairs.append(published_pair("event.sponsor"))
    ICP.set_param(KEY_PUBLISHED, ";".join(pairs))
env.cr.commit()
