# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade


@openupgrade.migrate()
def migrate(env, version):
    # v19 no longer set 'skipped' ("we now put a regular error"), v20 drops it;
    # without this the removed option would empty the state
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE account_move SET peppol_move_state = 'error'
        WHERE peppol_move_state = 'skipped'
        """,
    )
