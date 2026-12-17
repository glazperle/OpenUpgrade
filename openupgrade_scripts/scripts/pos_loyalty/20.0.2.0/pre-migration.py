# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade

_renamed_fields = [
    ("pos.order.line", "pos_order_line", "coupon_id", "card_id"),
]


@openupgrade.migrate()
def migrate(env, version):
    if openupgrade.column_exists(env.cr, "pos_order_line", "coupon_id"):
        openupgrade.rename_fields(env, _renamed_fields)
        # the end of the update keeps the external ids of fields the module
        # still defines
        openupgrade.rename_xmlids(
            env.cr,
            [
                (
                    "pos_loyalty.field_pos_order_line__coupon_id",
                    "pos_loyalty.field_pos_order_line__card_id",
                )
            ],
        )
