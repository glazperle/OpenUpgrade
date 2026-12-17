# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade

_renamed_fields = [
    ("pos.config", "pos_config", "basic_employee_ids", "cashier_employee_ids"),
    ("pos.config", "pos_config", "advanced_employee_ids", "manager_employee_ids"),
    ("pos.config", "pos_config", "minimal_employee_ids", "restrictive_employee_ids"),
]

_renamed_tables = [
    ("pos_hr_basic_employee_hr_employee", "pos_hr_cashier_employee_hr_employee"),
    ("pos_hr_advanced_employee_hr_employee", "pos_hr_manager_employee_hr_employee"),
    (
        "pos_hr_minimal_employee_hr_employee",
        "pos_hr_restrictive_employee_hr_employee",
    ),
]


def rename_employee_access_levels(env):
    """
    v20 renamed the access levels of the employees: basic is cashier, advanced
    is manager, minimal is restrictive (sales and payments, no discounts,
    refunds or cancellations). Rename the fields, their external ids (the end of
    the update keeps the ones of fields the module still defines) and their
    relation tables
    """
    tables = [
        (old, new)
        for old, new in _renamed_tables
        if openupgrade.table_exists(env.cr, old)
        and not openupgrade.table_exists(env.cr, new)
    ]
    if not tables:
        return
    openupgrade.rename_tables(env.cr, list(tables))
    for old, new in tables:
        openupgrade.logged_query(
            env.cr,
            "UPDATE ir_model_relation SET name = %s WHERE name = %s",
            (new, old),
        )
    openupgrade.rename_fields(env, _renamed_fields)
    openupgrade.rename_xmlids(
        env.cr,
        [
            (
                f"pos_hr.field_pos_config__{old_field}",
                f"pos_hr.field_pos_config__{new_field}",
            )
            for _model, _table, old_field, new_field in _renamed_fields
        ],
    )


@openupgrade.migrate()
def migrate(env, version):
    rename_employee_access_levels(env)
