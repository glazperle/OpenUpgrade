env = locals().get("env")
ICP = env["ir.config_parameter"]
KEY = "openupgrade_test_website_hr_recruitment.ids"
if not ICP.get_param(KEY):
    job = env["hr.job"].create({"name": "OU20 published job", "is_published": True})
    env.flush_all()
    env.cr.execute(
        "UPDATE hr_job SET published_date = '2025-05-05' WHERE id = %s", (job.id,)
    )
    ICP.set_param(KEY, str(job.id))
env.cr.commit()
