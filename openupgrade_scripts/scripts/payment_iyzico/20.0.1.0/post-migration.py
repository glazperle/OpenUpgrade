# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade


@openupgrade.migrate()
def migrate(env, version):
    openupgrade.load_data(env, "payment_iyzico", "20.0.1.0/noupdate_changes.xml")
    # changes of the methods the analysis matched with another provider module
    openupgrade.load_data(
        env, "payment_iyzico", "20.0.1.0/noupdate_changes-methods.xml"
    )
