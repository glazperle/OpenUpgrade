from odoo import Command

env = locals().get("env")
ICP = env["ir.config_parameter"]
KEY = "openupgrade_test_payment_stripe.ids"
provider = env.ref("payment.payment_provider_stripe", False)
if provider and not ICP.get_param(KEY):
    Provider = env["payment.provider"].with_context(active_test=False)
    twin = Provider.search(
        [("code", "=", provider.code), ("id", "!=", provider.id)], order="id", limit=1
    )
    if not twin:
        # a copy as for another company; it shares the methods in v19
        twin = provider.copy({"name": "OU20 stripe copy"})
    # credentials, so that the provider can be enabled
    vals = {}
    for name, field in Provider._fields.items():
        if getattr(field, "required_if_provider", None) != provider.code:
            continue
        if field.type == "char":
            vals[name] = "ou20"
        elif field.type == "many2one":
            domain = field.domain if isinstance(field.domain, list) else []
            vals[name] = env[field.comodel_name].search(domain, limit=1).id
    provider.write(vals)
    env.flush_all()
    env.cr.execute(
        "UPDATE payment_provider SET state = 'enabled' WHERE id = %s", (provider.id,)
    )
    env.cr.execute(
        "UPDATE payment_provider SET state = 'test' WHERE id = %s", (twin.id,)
    )
    env.invalidate_all()
    tx_id = 0
    # a transaction on a method v20 drops for the provider
    tx_id = (
        env["payment.transaction"]
        .create(
            {
                "provider_id": provider.id,
                "payment_method_id": env.ref("payment.payment_method_sofort").id,
                "amount": 10.0,
                "currency_id": env.company.currency_id.id,
                "partner_id": env["res.partner"]
                .create({"name": "OU20 stripe customer"})
                .id,
                "reference": "OU20-stripe",
            }
        )
        .id
    )
    # the provider of the module data does not serve Bancontact, its copy does
    provider.payment_method_ids = [
        Command.unlink(env.ref("payment.payment_method_bancontact").id)
    ]
    ICP.set_param(KEY, f"{provider.id},{twin.id},{tx_id}")
env.cr.commit()
