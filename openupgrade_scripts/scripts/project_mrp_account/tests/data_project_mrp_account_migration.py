env = locals().get("env")
# v19 default of an operation type: no analytic costs
warehouse = env["stock.warehouse"].search(
    [("company_id", "=", env.ref("base.main_company").id)], limit=1
)
warehouse.manu_type_id.analytic_costs = False
warehouse.manu_type_id.copy({"name": "OU20 manufacturing", "sequence_code": "OU20MO"})
env.cr.commit()
