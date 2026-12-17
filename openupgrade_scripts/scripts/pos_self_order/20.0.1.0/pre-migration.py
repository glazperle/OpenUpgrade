# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade


@openupgrade.migrate()
def migrate(env, version):
    """
    v20 refuses delivery addresses farther than delivery_max_distance_km from
    the sender address (default 10). v19 had no limit, and the migrated presets
    have no coordinates of their sender address yet: create the column with 0,
    no limit, for the existing presets
    """
    if openupgrade.column_exists(env.cr, "pos_preset", "delivery_max_distance_km"):
        return
    openupgrade.add_columns(
        env,
        [("pos.preset", "delivery_max_distance_km", "float", None, "pos_preset")],
    )
    openupgrade.logged_query(env.cr, "UPDATE pos_preset SET delivery_max_distance_km=0")
