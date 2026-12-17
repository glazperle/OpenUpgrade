# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade
from psycopg2 import sql

_state_subtypes = [
    "mrp.mrp_mo_in_cancelled",
    "mrp.mrp_mo_in_confirmed",
    "mrp.mrp_mo_in_done",
    "mrp.mrp_mo_in_progress",
    "mrp.mrp_mo_in_to_close",
]


def stock_scrap_production(env):
    """
    A v20 scrap of a manufacturing order is a scrap move linked to the order:
    a draft scrap by production_id (action_scrap), which validation turns into
    raw_material_production_id for a component (_prepare_scrap_move_vals). v19
    set the final link on the move of a done scrap already. The draft scrap
    moves the stock post-migration creates (and scraps that only had a work
    order) get it here, from the order of the scrap or of its work order. The
    order name is the origin when the scrap had none, as v19 did.
    """
    if not openupgrade.table_exists(env.cr, "stock_scrap") or not (
        openupgrade.column_exists(env.cr, "stock_scrap", "production_id")
        and openupgrade.column_exists(env.cr, "stock_move", "scrap_id")
    ):
        return
    openupgrade.logged_query(
        env.cr,
        """
        WITH scrap_production AS (
            SELECT sm.id AS move_id, mp.id AS production_id, mp.name,
                sm.state = 'draft' OR EXISTS (
                    SELECT 1 FROM stock_move finished
                    WHERE finished.production_id = mp.id
                    AND finished.product_id = sm.product_id
                    AND finished.id != sm.id
                    AND finished.is_scrap IS NOT TRUE
                ) AS is_finished
            FROM stock_move sm
            JOIN stock_scrap ss ON ss.id = sm.scrap_id
            LEFT JOIN mrp_workorder wo ON wo.id = ss.workorder_id
            JOIN mrp_production mp
                ON mp.id = COALESCE(ss.production_id, wo.production_id)
            WHERE sm.production_id IS NULL
            AND sm.raw_material_production_id IS NULL
        )
        UPDATE stock_move sm
        SET production_id = CASE WHEN sp.is_finished THEN sp.production_id END,
            raw_material_production_id = CASE
                WHEN NOT sp.is_finished THEN sp.production_id
            END,
            origin = COALESCE(sm.origin, sp.name)
        FROM scrap_production sp
        WHERE sm.id = sp.move_id
        """,
    )


def stock_package_history_production(env):
    """
    v20 links the package history to the manufacturing order of its move lines
    (stock.package#_get_package_vals) and prints the packages of a done order
    from it. Link the history of v19 the same way.
    """
    if not openupgrade.column_exists(
        env.cr, "stock_move_line", "package_history_id"
    ) or not openupgrade.column_exists(
        env.cr, "stock_package_history", "production_id"
    ):
        return
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE stock_package_history sph
        SET production_id = history.production_id
        FROM (
            SELECT sml.package_history_id, MIN(sm.production_id) AS production_id
            FROM stock_move_line sml
            JOIN stock_move sm ON sm.id = sml.move_id
            WHERE sml.package_history_id IS NOT NULL
            AND sm.production_id IS NOT NULL
            GROUP BY sml.package_history_id
        ) history
        WHERE history.package_history_id = sph.id
        AND sph.production_id IS NULL
        """,
    )


def mrp_unbuild_lot_ids(env):
    """The lot of an unbuild order is one of its lots in v20"""
    if not openupgrade.column_exists(env.cr, "mrp_unbuild", "lot_id"):
        return
    field = env["mrp.unbuild"]._fields["lot_ids"]
    openupgrade.logged_query(
        env.cr,
        sql.SQL(
            """
            INSERT INTO {relation} ({column1}, {column2})
            SELECT id, lot_id FROM mrp_unbuild WHERE lot_id IS NOT NULL
            ON CONFLICT DO NOTHING
            """
        ).format(
            relation=sql.Identifier(field.relation),
            column1=sql.Identifier(field.column1),
            column2=sql.Identifier(field.column2),
        ),
    )


def mrp_production_is_planned(env):
    """
    A manufacturing order is planned in v20 when all its work orders that are
    not cancelled are planned (v19: one planned work order), and is not planned
    without work orders. The field stays stored and is not recomputed by the
    update.
    """
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE mrp_production mp
        SET is_planned = wo.is_planned
        FROM (
            SELECT production_id,
                BOOL_AND(
                    state = 'cancel'
                    OR (date_start IS NOT NULL AND date_finished IS NOT NULL)
                ) AS is_planned
            FROM mrp_workorder
            GROUP BY production_id
        ) wo
        WHERE wo.production_id = mp.id
        AND mp.is_planned IS DISTINCT FROM wo.is_planned
        """,
    )
    # without work orders, v20 computes False
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE mrp_production mp SET is_planned = FALSE
        WHERE mp.is_planned
        AND NOT EXISTS (
            SELECT 1 FROM mrp_workorder wo WHERE wo.production_id = mp.id
        )
        """,
    )


def mrp_production_state_subtypes(env):
    """
    v19 had one message subtype per state of a manufacturing order, v20 one
    for all state changes. Messages and followers subscribed to one of the old
    subtypes get the new one, then the old subtypes are deleted.
    """
    new_subtype = env.ref("mrp.mt_mo_state", raise_if_not_found=False)
    old_ids = tuple(
        record.id
        for record in (
            env.ref(xml_id, raise_if_not_found=False) for xml_id in _state_subtypes
        )
        if record
    )
    if not new_subtype or not old_ids:
        return
    openupgrade.logged_query(
        env.cr,
        "UPDATE mail_message SET subtype_id = %s WHERE subtype_id IN %s",
        (new_subtype.id, old_ids),
    )
    openupgrade.logged_query(
        env.cr,
        """
        INSERT INTO mail_followers_mail_message_subtype_rel
            (mail_followers_id, mail_message_subtype_id)
        SELECT DISTINCT mail_followers_id, %s
        FROM mail_followers_mail_message_subtype_rel
        WHERE mail_message_subtype_id IN %s
        ON CONFLICT DO NOTHING
        """,
        (new_subtype.id, old_ids),
    )
    openupgrade.logged_query(
        env.cr,
        """
        DELETE FROM mail_followers_mail_message_subtype_rel
        WHERE mail_message_subtype_id IN %s
        """,
        (old_ids,),
    )
    env.invalidate_all()
    openupgrade.delete_records_safely_by_xml_id(env, _state_subtypes)


@openupgrade.migrate()
def migrate(env, version):
    stock_scrap_production(env)
    stock_package_history_production(env)
    mrp_unbuild_lot_ids(env)
    mrp_production_is_planned(env)
    mrp_production_state_subtypes(env)
