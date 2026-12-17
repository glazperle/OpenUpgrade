# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade

_renamed_fields = [
    ("repair.order", "repair_order", "product_uom", "uom_id"),
]


@openupgrade.migrate()
def migrate(env, version):
    if openupgrade.column_exists(env.cr, "repair_order", "product_uom"):
        openupgrade.rename_fields(env, _renamed_fields)
    # v20 has no state for repairs in progress: a confirmed repair is ended directly
    openupgrade.logged_query(
        env.cr,
        "UPDATE repair_order SET state = 'confirmed' WHERE state = 'under_repair'",
    )
