# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade
from psycopg2 import sql

# list of an employee to keep when v19 had them in several lists: v19 gave the role
# of manager first, then minimal (restrictive), v20 checks cashier before them
_exclusive_lists = [
    ("pos_hr_cashier_employee_hr_employee", "pos_hr_manager_employee_hr_employee"),
    ("pos_hr_cashier_employee_hr_employee", "pos_hr_restrictive_employee_hr_employee"),
    ("pos_hr_restrictive_employee_hr_employee", "pos_hr_manager_employee_hr_employee"),
]


def pos_config_exclusive_lists(env):
    """
    v19 gave an employee listed in several lists the role of the highest one
    (manager, then minimal). v20 checks the cashier list first: keep each employee
    in the list of the role v19 gave them only
    """
    for table, dominant_table in _exclusive_lists:
        openupgrade.logged_query(
            env.cr,
            sql.SQL(
                """
                DELETE FROM {table} rel
                USING {dominant_table} dominant
                WHERE dominant.pos_config_id = rel.pos_config_id
                AND dominant.hr_employee_id = rel.hr_employee_id
                """
            ).format(
                table=sql.Identifier(table),
                dominant_table=sql.Identifier(dominant_table),
            ),
        )


def pos_config_all_employees(env):
    """
    In v19, an empty list of employees with basic access (archived employees don't
    count) let all employees of the company log in, as cashiers unless they were
    in another list. v20 only lets the listed employees log in: list them
    explicitly for the configurations using the employee login, the employees of
    point of sale managers as managers
    """
    env.cr.execute(
        """
        SELECT pc.id
        FROM pos_config pc
        WHERE pc.module_pos_hr
        AND NOT EXISTS (
            SELECT 1
            FROM pos_hr_cashier_employee_hr_employee rel
            JOIN hr_employee he ON he.id = rel.hr_employee_id
            WHERE rel.pos_config_id = pc.id AND he.active
        )
        """
    )
    config_ids = [row[0] for row in env.cr.fetchall()]
    if not config_ids:
        return
    manager_users = env.ref("point_of_sale.group_pos_manager").all_user_ids
    for config in env["pos.config"].browse(config_ids):
        employees = (
            env["hr.employee"]
            .sudo()
            .search([("company_id", "=", config.company_id.id)])
        )
        managers = employees.filtered(
            lambda employee: employee.user_id in manager_users
        )
        cashiers = (
            employees
            - managers
            - config.manager_employee_ids
            - config.restrictive_employee_ids
        )
        for table, records in (
            ("pos_hr_cashier_employee_hr_employee", cashiers),
            ("pos_hr_manager_employee_hr_employee", managers),
        ):
            if not records:
                continue
            openupgrade.logged_query(
                env.cr,
                sql.SQL(
                    """
                    INSERT INTO {table} (pos_config_id, hr_employee_id)
                    SELECT %s, employee_id FROM unnest(%s) AS employee_id
                    ON CONFLICT DO NOTHING
                    """
                ).format(table=sql.Identifier(table)),
                (config.id, records.ids),
            )


@openupgrade.migrate()
def migrate(env, version):
    pos_config_exclusive_lists(env)
    pos_config_all_employees(env)
    env["pos.config"].invalidate_model(
        ["cashier_employee_ids", "manager_employee_ids", "restrictive_employee_ids"]
    )
