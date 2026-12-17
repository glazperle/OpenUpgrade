env = locals().get("env")
# a French company with the v19 chart of accounts
# the data of l10n_fr_hr_holidays may have created the company already
company = env["res.company"].search([("name", "=", "OU20 FR company")], limit=1) or env[
    "res.company"
].create({"name": "OU20 FR company", "country_id": env.ref("base.fr").id})
env["account.chart.template"].try_loading("fr", company, install_demo=False)
env.cr.commit()
