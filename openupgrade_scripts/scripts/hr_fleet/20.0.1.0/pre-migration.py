# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade


@openupgrade.migrate()
def migrate(env, version):
    # v20 has no responsible type fleet manager: ask at launch instead
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE mail_activity_plan_template SET responsible_type='on_demand'
        WHERE responsible_type='fleet_manager'
        """,
    )
