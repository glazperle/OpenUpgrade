# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade

_renamed_fields = [
    (
        "purchase.order.line",
        "purchase_order_line",
        "location_final_id",
        "forecasted_location_id",
    ),
]


def purchase_order_line_date_promised(env):
    """
    v20 stores the promised date of a line when the order is confirmed (the
    planned date at that moment) and rates the vendors' punctuality on it
    (on-time rate, vendor delay report); v19 used the planned date. Set it for
    the lines of confirmed orders, also of cancelled orders that had been
    confirmed, so the rates keep their history.
    """
    if openupgrade.column_exists(env.cr, "purchase_order_line", "date_promised"):
        return
    openupgrade.logged_query(
        env.cr,
        """
        ALTER TABLE purchase_order_line
        ADD COLUMN date_promised timestamp without time zone
        """,
    )
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE purchase_order_line pol
        SET date_promised = pol.date_planned
        FROM purchase_order po
        WHERE po.id = pol.order_id
        AND pol.display_type IS NULL
        AND (
            po.state = 'purchase'
            OR (po.state = 'cancel' AND po.date_approve IS NOT NULL)
        )
        """,
    )


def purchase_order_date_promised(env):
    """New stored compute: the earliest promised date of the lines."""
    if openupgrade.column_exists(env.cr, "purchase_order", "date_promised"):
        return
    openupgrade.logged_query(
        env.cr,
        """
        ALTER TABLE purchase_order
        ADD COLUMN date_promised timestamp without time zone
        """,
    )
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE purchase_order po
        SET date_promised = sub.date_promised
        FROM (
            SELECT order_id, MIN(date_promised) AS date_promised
            FROM purchase_order_line
            WHERE display_type IS NULL AND date_promised IS NOT NULL
            GROUP BY order_id
        ) sub
        WHERE sub.order_id = po.id AND po.state IN ('purchase', 'cancel')
        """,
    )


@openupgrade.migrate()
def migrate(env, version):
    openupgrade.rename_fields(env, _renamed_fields)
    purchase_order_line_date_promised(env)
    purchase_order_date_promised(env)
