env = locals().get("env")
employee = env["hr.employee"].create({"name": "OU20 equipment user"})
env["maintenance.equipment"].create(
    {
        "name": "OU20 laptop",
        "equipment_assign_to": "employee",
        "employee_id": employee.id,
    }
)
department = env["hr.department"].create({"name": "OU20 workshop"})
env["maintenance.equipment"].create(
    {
        "name": "OU20 drill",
        "equipment_assign_to": "department",
        "department_id": department.id,
    }
)
env.cr.commit()
