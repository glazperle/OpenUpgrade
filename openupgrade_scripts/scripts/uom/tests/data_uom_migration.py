env = locals().get("env")
env["ir.config_parameter"].set_param(
    "openupgrade_test_uom.form_action", str(env.ref("uom.product_uom_form_action").id)
)
env.cr.commit()
