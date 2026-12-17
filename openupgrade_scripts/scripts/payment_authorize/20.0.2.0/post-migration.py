# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade


@openupgrade.migrate()
def migrate(env, version):
    # changes of the methods the analysis matched with another provider module
    openupgrade.load_data(
        env, "payment_authorize", "20.0.2.0/noupdate_changes-methods.xml"
    )
