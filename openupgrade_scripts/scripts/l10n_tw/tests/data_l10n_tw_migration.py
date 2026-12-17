env = locals().get("env")
# a Taiwanese company with its chart, its taxes carry the tag 'P VAT EX 73'
company = env["res.company"].create(
    {"name": "OU20 TW chart company", "country_id": env.ref("base.tw").id}
)
env["account.chart.template"].try_loading("tw", company, install_demo=False)
env.cr.commit()
