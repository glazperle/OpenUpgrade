# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade


@openupgrade.migrate()
def migrate(env, version):
    # the transformation leaves out provider_id of the methods, set by the
    # post-migration of payment
    openupgrade.load_data(
        env,
        "payment_buckaroo",
        "20.0.2.0/noupdate_changes.xml",
        xml_transformation_filename="20.0.2.0/noupdate_changes-transformation.xml",
    )
    # changes of the methods the analysis matched with another provider module
    openupgrade.load_data(
        env, "payment_buckaroo", "20.0.2.0/noupdate_changes-methods.xml"
    )
