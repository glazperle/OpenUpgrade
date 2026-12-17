env = locals().get("env")
# remember the custom providers that use the v19 redirect form
old_view = env.ref("payment_custom.redirect_form", False)
if old_view:
    providers = (
        env["payment.provider"]
        .with_context(active_test=False)
        .search([("redirect_form_view_id", "=", old_view.id)])
    )
    env["ir.config_parameter"].set_param(
        "openupgrade_test_payment_custom.provider_ids",
        ",".join(str(i) for i in providers.ids),
    )

# custom providers in use whose default method is inactive (state set without
# the activation, e.g. by an earlier migration), so v19 does not offer it; the
# only active method belongs to disabled providers. The transfer provider of the
# module data is in test mode, the second one is enabled. A third enabled
# provider has an active method of its own, which v19 offers.
transfer = env.ref("payment.payment_provider_transfer", False)
ICP = env["ir.config_parameter"]
# (the offer is checked on an invoice: needs account)
if (
    transfer
    and "account.move" in env
    and not ICP.get_param("openupgrade_test_payment_custom.enabled_ids")
):
    Provider = env["payment.provider"].with_context(active_test=False)
    second = Provider.search(
        [("custom_mode", "=", "wire_transfer"), ("id", "!=", transfer.id)],
        order="id",
        limit=1,
    )
    if not second:
        second = transfer.copy({"name": "OU20 second transfer"})
    portal_user = (
        env["res.users"]
        .with_context(no_reset_password=True)
        .create(
            {
                "name": "OU20 portal customer",
                "login": "ou20_portal",
                "group_ids": [(6, 0, [env.ref("base.group_portal").id])],
            }
        )
    )
    partner = portal_user.partner_id
    invoice = env["account.move"].create(
        {
            "move_type": "out_invoice",
            "partner_id": partner.id,
            "company_id": transfer.company_id.id,
            "invoice_line_ids": [
                (0, 0, {"name": "OU20 transfer", "quantity": 1, "price_unit": 100.0})
            ],
        }
    )
    invoice.action_post()
    env.flush_all()
    env.cr.execute(
        "UPDATE payment_provider SET state = 'test', is_published = TRUE WHERE id = %s",
        (transfer.id,),
    )
    env.cr.execute(
        "UPDATE payment_provider SET state = 'enabled', is_published = FALSE"
        " WHERE id = %s",
        (second.id,),
    )
    env.cr.execute(
        """
        UPDATE payment_method SET active = (code = 'cash_on_delivery')
        WHERE code IN ('wire_transfer', 'cash_on_delivery')
        """
    )
    offered = Provider.create(
        {
            "name": "OU20 provider offered",
            "code": "none",
            "company_id": transfer.company_id.id,
        }
    )
    offered_method = env["payment.method"].create(
        {
            "name": "OU20 bank transfer",
            "code": "ou20transfer",
            "image": (
                "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR4nGNgYGD4DwABBAEA"
                "wS2OUAAAAABJRU5ErkJggg=="
            ),
            "active": True,
            "provider_ids": [(6, 0, offered.ids)],
        }
    )
    env.flush_all()
    env.cr.execute(
        "UPDATE payment_provider SET state = 'enabled', is_published = TRUE"
        " WHERE id = %s",
        (offered.id,),
    )
    ICP.set_param(
        "openupgrade_test_payment_custom.enabled_ids",
        f"{transfer.id},{second.id},{invoice.id},{portal_user.id},{offered.id}",
    )
env.cr.commit()
