env = locals().get("env")
# a step with another Font Awesome icon than the default
step = env["onboarding.onboarding.step"].search([], order="id", limit=1)
if step:
    step.done_icon = "fa-check"
    env["ir.config_parameter"].set_param("openupgrade_test_onboarding.step_id", step.id)
env.cr.commit()
