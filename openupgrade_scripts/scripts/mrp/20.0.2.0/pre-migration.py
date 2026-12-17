# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade
from psycopg2 import sql

_renamed_fields = [
    ("mrp.bom", "mrp_bom", "product_uom_id", "uom_id"),
    ("mrp.bom.byproduct", "mrp_bom_byproduct", "product_uom_id", "uom_id"),
    ("mrp.bom.line", "mrp_bom_line", "product_uom_id", "uom_id"),
    ("mrp.production", "mrp_production", "product_uom_id", "uom_id"),
    (
        "mrp.production",
        "mrp_production",
        "location_final_id",
        "forecasted_location_id",
    ),
    ("mrp.unbuild", "mrp_unbuild", "product_uom_id", "uom_id"),
    ("mrp.workcenter.capacity", "mrp_workcenter_capacity", "product_uom_id", "uom_id"),
]

_lot_label_formats = {"pdf": "4x12_lots", "zpl": "zpl_lots"}


def rename_fields_once(env):
    """rename_fields, skipping fields renamed already (second run)"""
    openupgrade.rename_fields(
        env,
        [
            spec
            for spec in _renamed_fields
            if openupgrade.column_exists(env.cr, spec[1], spec[2])
            and not openupgrade.column_exists(env.cr, spec[1], spec[3])
        ],
    )


def mrp_production_durations(env):
    """
    duration and duration_expected of a manufacturing order are stored in v20,
    as the sums over its work orders (both stored in v19). Fill them by SQL
    instead of an ORM compute over all orders.
    """
    if openupgrade.column_exists(env.cr, "mrp_production", "duration"):
        return
    openupgrade.logged_query(
        env.cr,
        """
        ALTER TABLE mrp_production
            ADD COLUMN duration double precision DEFAULT 0,
            ADD COLUMN duration_expected double precision DEFAULT 0;
        ALTER TABLE mrp_production
            ALTER COLUMN duration DROP DEFAULT,
            ALTER COLUMN duration_expected DROP DEFAULT
        """,
    )
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE mrp_production mp
        SET duration = wo.duration, duration_expected = wo.duration_expected
        FROM (
            SELECT production_id,
                SUM(COALESCE(duration, 0)) AS duration,
                SUM(COALESCE(duration_expected, 0)) AS duration_expected
            FROM mrp_workorder
            GROUP BY production_id
        ) wo
        WHERE wo.production_id = mp.id
        """,
    )


def mrp_production_note(env):
    """
    The new note of an order is computed from the new note of its BoM, empty
    for existing orders. Create the column, else the ORM computes all orders.
    """
    if not openupgrade.column_exists(env.cr, "mrp_production", "note"):
        openupgrade.logged_query(
            env.cr, "ALTER TABLE mrp_production ADD COLUMN note text"
        )


def stock_picking_type_lot_labels(env):
    """
    The lot labels printed for manufacturing orders use the lot label formats
    of stock in v20. v19 printed one label per lot, as PDF or ZPL.
    """
    for column in ("done_mrp_lot_label_to_print", "generated_mrp_lot_label_to_print"):
        if not openupgrade.column_exists(env.cr, "stock_picking_type", column):
            continue
        for old, new in _lot_label_formats.items():
            openupgrade.logged_query(
                env.cr,
                sql.SQL(
                    "UPDATE stock_picking_type SET {col} = %s WHERE {col} = %s"
                ).format(col=sql.Identifier(column)),
                (new, old),
            )


def _reception_report_group_used(env):
    """
    Whether somebody had the v19 group mrp.group_mrp_reception_report, by the
    setting (implied for internal users) or as an active user, directly or
    through a group implying it. None when the group is gone (deleted at the end
    of the first run).
    """
    env.cr.execute(
        """
        SELECT res_id FROM ir_model_data
        WHERE model = 'res.groups' AND module = 'mrp'
        AND name = 'group_mrp_reception_report'
        """
    )
    row = env.cr.fetchone()
    if not row:
        return None
    # the group and the groups implying it, directly or through other groups
    env.cr.execute(
        """
        WITH RECURSIVE report_groups AS (
            SELECT %(group)s AS id
            UNION
            SELECT rel.gid
            FROM res_groups_implied_rel rel
            JOIN report_groups ON report_groups.id = rel.hid
        )
        SELECT EXISTS (
            SELECT 1
            FROM report_groups
            JOIN ir_model_data user_group
                ON user_group.res_id = report_groups.id
                AND user_group.model = 'res.groups'
                AND user_group.module = 'base'
                AND user_group.name = 'group_user'
        ) OR EXISTS (
            SELECT 1
            FROM res_groups_users_rel rel
            JOIN report_groups ON report_groups.id = rel.gid
            JOIN res_users ru ON ru.id = rel.uid AND ru.active
        )
        """,
        {"group": row[0]},
    )
    return env.cr.fetchone()[0]


def auto_show_allocation_report(env):
    """
    v19 showed and printed the allocation report of manufacturing orders only
    for users of the deleted group mrp.group_mrp_reception_report. Without
    anybody in that group, the show flag of manufacturing operation types is
    cleared (the stock pre-migration leaves these types to this one). With
    the group, v19 printed it without the show flag, v20 prints it only with
    that flag: such operation types are reported, setting the flag would add
    the report popup v19 didn't show.
    """
    if not openupgrade.column_exists(
        env.cr, "stock_picking_type", "auto_show_allocation_report"
    ):
        return
    used = _reception_report_group_used(env)
    if used is None:
        return
    if not used:
        openupgrade.logged_query(
            env.cr,
            """
            UPDATE stock_picking_type
            SET auto_show_allocation_report = FALSE
            WHERE auto_show_allocation_report AND code = 'mrp_operation'
            """,
        )
        return
    env.cr.execute(
        """
        SELECT ARRAY_AGG(id ORDER BY id) FROM stock_picking_type
        WHERE code = 'mrp_operation'
        AND auto_show_allocation_report IS NOT TRUE
        AND (auto_print_mrp_reception_report OR auto_print_mrp_reception_report_labels)
        """
    )
    ids = env.cr.fetchone()[0]
    if ids:
        openupgrade.message(
            env.cr,
            "mrp",
            "stock_picking_type",
            "auto_show_allocation_report",
            "Manufacturing operation types %s print the allocation report or its "
            "labels only with 'Show Allocation Report' in v20, which v19 didn't "
            "need: set it where the report should be printed",
            ids,
        )


@openupgrade.migrate()
def migrate(env, version):
    rename_fields_once(env)
    mrp_production_durations(env)
    mrp_production_note(env)
    stock_picking_type_lot_labels(env)
    auto_show_allocation_report(env)
