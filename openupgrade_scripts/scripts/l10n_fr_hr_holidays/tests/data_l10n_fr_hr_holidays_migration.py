env = locals().get("env")
# the data of l10n_fr_account may have created the company already
company = env["res.company"].search([("name", "=", "OU20 FR company")], limit=1) or env[
    "res.company"
].create({"name": "OU20 FR company", "country_id": env.ref("base.fr").id})
work_entry_type = env["hr.work.entry.type"].create(
    {"name": "OU20 FR paid time off", "code": "OU20FR"}
)
leave_type = env["hr.leave.type"].create(
    {
        "name": "OU20 FR paid time off",
        "company_id": company.id,
        "work_entry_type_id": work_entry_type.id,
    }
)
company.l10n_fr_reference_leave_type = leave_type
env.cr.commit()
