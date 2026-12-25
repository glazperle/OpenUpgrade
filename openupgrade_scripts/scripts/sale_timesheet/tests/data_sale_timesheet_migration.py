from odoo import Command

env = locals().get("env")
Users = env["res.users"].with_context(no_reset_password=True)
if not Users.search([("login", "=", "ou20_billing")]):
    Users.create(
        {
            "name": "OU20 billing user",
            "login": "ou20_billing",
            "group_ids": [
                Command.set(
                    [
                        env.ref("base.group_user").id,
                        env.ref("account.group_account_invoice").id,
                    ]
                )
            ],
        }
    )

# an invoiced timesheet (own records, the database may have none)
if not env["ir.config_parameter"].get_param("openupgrade_test_sale_timesheet.invoiced"):
    invoiced_project = env["project.project"].create(
        {"name": "OU20 invoiced timesheet project", "allow_timesheets": True}
    )
    timesheet = env["account.analytic.line"].create(
        {
            "name": "OU20 invoiced timesheet",
            "project_id": invoiced_project.id,
            "employee_id": env["hr.employee"]
            .create({"name": "OU20 invoiced timesheet employee"})
            .id,
            "unit_amount": 1.0,
        }
    )
    invoice = env["account.move"].create(
        {
            "move_type": "out_invoice",
            "partner_id": env["res.partner"]
            .create({"name": "OU20 invoiced timesheet customer"})
            .id,
            "invoice_line_ids": [
                Command.create({"name": "OU20 timesheet", "price_unit": 10.0})
            ],
        }
    )
    env.flush_all()
    env.cr.execute(
        "UPDATE account_analytic_line SET timesheet_invoice_id = %s WHERE id = %s",
        (invoice.id, timesheet.id),
    )
    env["ir.config_parameter"].set_param(
        "openupgrade_test_sale_timesheet.invoiced",
        f"{timesheet.id},{invoice.id}",
    )

# timesheets with a v19 billable type, and without one (computed after migration)
Line = env["account.analytic.line"]
if not Line.search([("name", "=like", "OU20 timesheet %")]):
    company = env.company
    project = env["project.project"].create(
        {
            "name": "OU20 timesheet project",
            "allow_timesheets": True,
            "allow_billable": False,
            "company_id": company.id,
        }
    )
    employee = env["hr.employee"].create(
        {"name": "OU20 timesheet employee", "company_id": company.id}
    )
    service = env["product.product"].create(
        {
            "name": "OU20 timesheet service",
            "type": "service",
            "invoice_policy": "delivery",
            "service_type": "timesheet",
        }
    )
    order = env["sale.order"].create(
        {
            "partner_id": env["res.partner"]
            .create({"name": "OU20 timesheet customer"})
            .id,
            "company_id": company.id,
            "order_line": [
                Command.create({"product_id": service.id, "product_uom_qty": 10})
            ],
        }
    )
    timesheets = Line.create(
        [
            {
                "name": f"OU20 timesheet {name}",
                "project_id": project.id,
                "employee_id": employee.id,
                "unit_amount": 1.0,
            }
            for name in ("non billable", "revenues", "not computed", "on order line")
        ]
    )
    env.flush_all()
    by_name = {timesheet.name: timesheet.id for timesheet in timesheets}
    # as stored for a timesheet billed on timesheets with a positive amount
    env.cr.execute(
        "UPDATE account_analytic_line SET timesheet_invoice_type = 'timesheet_revenues'"
        " WHERE id = %s",
        (by_name["OU20 timesheet revenues"],),
    )
    # no stored billable type: computed in v20, a cost line by its amount
    env.cr.execute(
        "UPDATE account_analytic_line"
        " SET timesheet_invoice_type = NULL, amount = -10 WHERE id = %s",
        (by_name["OU20 timesheet not computed"],),
    )
    env.cr.execute(
        "UPDATE account_analytic_line"
        " SET timesheet_invoice_type = NULL, so_line = %s WHERE id = %s",
        (order.order_line.id, by_name["OU20 timesheet on order line"]),
    )
env["ir.filters"].create(
    [
        {
            "name": f"OU20 {model}",
            "model_id": model,
            "user_ids": False,
            "domain": "['|', ('timesheet_invoice_type', 'in', "
            "['billable_time', 'non_billable', 'service_revenues', "
            "'other_revenues', 'other_costs']), "
            "('timesheet_invoice_id', '=', False)]",
            "context": "{'group_by': ['timesheet_invoice_type']}",
        }
        for model in ("account.analytic.line", "timesheets.analysis.report")
    ]
)
env.cr.commit()
