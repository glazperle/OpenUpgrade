env = locals().get("env")
# a Croatian company on the kuna chart, its taxes carry the tag of line I.2.3
company = env["res.company"].create(
    {"name": "OU20 HR kuna company", "country_id": env.ref("base.hr").id}
)
env["account.chart.template"].try_loading("hr_kuna", company, install_demo=False)
env.cr.commit()
