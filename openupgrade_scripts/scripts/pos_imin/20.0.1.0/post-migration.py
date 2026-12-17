# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade


def pos_config_imin_printers(env):
    """
    v19 looked for the iMin printer of the device when a configuration used other
    devices, printed the receipts on it and opened the cash drawer through it.
    v20 only does that with an iMin receipt printer on the configuration: create
    one for these configurations, with their cash drawer setting
    """
    if openupgrade.column_exists(env.cr, "pos_config", "iface_cashdrawer"):
        env.cr.execute(
            """
            SELECT id, COALESCE(iface_cashdrawer, FALSE)
            FROM pos_config
            WHERE other_devices
            ORDER BY id
            """
        )
    else:
        env.cr.execute(
            "SELECT id, FALSE FROM pos_config WHERE other_devices ORDER BY id"
        )
    printers = {}
    for config_id, use_cashdrawer in env.cr.fetchall():
        if use_cashdrawer not in printers:
            printers[use_cashdrawer] = env["pos.printer"].create(
                {
                    "name": "iMin",
                    "printer_type": "imin",
                    "use_type": "receipt",
                    "use_cashdrawer": use_cashdrawer,
                }
            )
        printers[use_cashdrawer].pos_config_ids = [(4, config_id)]


@openupgrade.migrate()
def migrate(env, version):
    pos_config_imin_printers(env)
