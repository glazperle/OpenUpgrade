env = locals().get("env")
AnalyticLine = env["account.analytic.line"]
if not AnalyticLine.search([("name", "=like", "OU20 billable %")]):
    project_plan, _other_plans = env["account.analytic.plan"]._get_all_plans()
    account = env["account.analytic.account"].create(
        {
            "name": "OU20 billable type account",
            "plan_id": project_plan.id,
            "company_id": False,
        }
    )
    material = env["product.product"].create(
        {"name": "OU20 billable material", "type": "consu"}
    )
    lines = AnalyticLine.create(
        [
            {"name": "OU20 billable cost", "account_id": account.id, "amount": -50.0},
            {
                "name": "OU20 billable revenue",
                "account_id": account.id,
                "amount": 50.0,
            },
            {
                "name": "OU20 billable material",
                "account_id": account.id,
                "amount": 20.0,
                "product_id": material.id,
            },
            {
                "name": "OU20 billable vendor bill",
                "account_id": account.id,
                "amount": -30.0,
            },
        ]
    )
    env.flush_all()
    # the analytic line of a vendor bill line without purchase order
    env.cr.execute(
        "UPDATE account_analytic_line SET category = 'vendor_bill' WHERE id = %s",
        (lines[3].id,),
    )
env.cr.commit()
