env = locals().get("env")
ICP = env["ir.config_parameter"]


def published_pair(model):
    """A published and an unpublished record of the model."""
    Model = env[model].with_context(active_test=False)
    published = Model.search([("is_published", "=", True)], limit=1)
    hidden = Model.search([("is_published", "=", False)], limit=1)
    if not published:
        published = Model.search([("id", "!=", hidden.id)], limit=1)
        published.is_published = True
    if not hidden:
        hidden = Model.search([("id", "!=", published.id)], limit=1)
        hidden.is_published = False
    return f"{model}:{published.id}:{hidden.id}"


KEY_PUBLISHED = "openupgrade_test_website_profile.published"
if not ICP.get_param(KEY_PUBLISHED):
    # one published and one unpublished record per model
    pairs = []
    pairs.append(published_pair("gamification.badge"))
    ICP.set_param(KEY_PUBLISHED, ";".join(pairs))
env.cr.commit()
