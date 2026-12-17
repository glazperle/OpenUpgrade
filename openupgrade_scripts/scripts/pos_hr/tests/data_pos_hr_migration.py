env = locals().get("env")
company = env.company
manager_user = env["res.users"].create(
    {
        "name": "OU20 pos_hr manager",
        "login": "ou20_pos_hr_manager",
        "group_ids": [(6, 0, env.ref("point_of_sale.group_pos_manager").ids)],
    }
)
employees = env["hr.employee"].create(
    [
        {"name": f"OU20 pos_hr {name}", "company_id": company.id}
        for name in (
            "basic",
            "advanced",
            "minimal",
            "other",
            "archived",
            "both",
            "boss",
        )
    ]
)
basic, advanced, minimal, other, archived, both, boss = employees
archived.active = False
env["hr.employee"].create(
    {
        "name": "OU20 pos_hr manager",
        "company_id": company.id,
        "user_id": manager_user.id,
    }
)
# basic, advanced and minimal access of each configuration
for code, name, module_pos_hr, lists in (
    ("OUHR1", "listed", True, (basic | both | boss, advanced | boss, minimal | both)),
    ("OUHR2", "all", True, (env["hr.employee"], advanced, minimal)),
    ("OUHR3", "archivedonly", True, (archived, advanced, minimal)),
    ("OUHR4", "off", False, (env["hr.employee"],) * 3),
):
    journal, payment_method_ids = env["pos.config"]._create_journal_and_payment_methods(
        cash_journal_vals={"name": f"OU20 pos_hr {name} cash", "code": code}
    )
    env["pos.config"].create(
        {
            "name": f"OU20 pos_hr {name}",
            "journal_id": journal.id,
            "payment_method_ids": [(6, 0, payment_method_ids)],
            "module_pos_hr": module_pos_hr,
            "basic_employee_ids": [(6, 0, lists[0].ids)],
            "advanced_employee_ids": [(6, 0, lists[1].ids)],
            "minimal_employee_ids": [(6, 0, lists[2].ids)],
        }
    )
env.cr.commit()
