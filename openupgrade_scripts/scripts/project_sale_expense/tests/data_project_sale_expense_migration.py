env = locals().get("env")
plan = env["account.analytic.plan"].browse(
    int(env["ir.config_parameter"].get_param("analytic.project_plan"))
)
account = env["account.analytic.account"].create(
    {"name": "OU20 expense analytic", "plan_id": plan.id}
)
product = env["product.product"].create(
    {"name": "OU20 expense product", "can_be_expensed": True, "type": "service"}
)
expense = env["hr.expense"].create(
    {
        "name": "OU20 expense",
        "employee_id": env.ref("hr.employee_admin").id,
        "product_id": product.id,
        "total_amount_currency": 50.0,
        "payment_mode": "own_account",
        "analytic_distribution": {str(account.id): 100},
    }
)
expense.action_submit()
expense.action_approve()
wizard = (
    env["hr.expense.post.wizard"]
    .with_context(active_ids=expense.ids, active_model="hr.expense")
    .create({})
)
wizard.action_post_entry()
order = env["sale.order"].create(
    {
        "partner_id": env.ref("base.partner_admin").id,
        "order_line": [
            (
                0,
                0,
                {
                    "product_id": product.id,
                    "product_uom_qty": 1,
                    "price_unit": 20.0,
                    "is_expense": True,
                },
            )
        ],
    }
)
env["account.analytic.line"].create(
    [
        {"name": "OU20 other cost", "account_id": account.id, "amount": -10.0},
        {
            "name": "OU20 expense revenue",
            "account_id": account.id,
            "amount": 20.0,
            "so_line": order.order_line.id,
        },
    ]
)
env.flush_all()
if not env["account.analytic.line"].search(
    [("move_line_id.expense_id", "=", expense.id)]
):
    raise ValueError("the posted expense has no analytic line")
env.cr.commit()
