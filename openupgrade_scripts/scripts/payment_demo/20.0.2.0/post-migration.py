# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade


@openupgrade.migrate()
def migrate(env, version):
    # the transformation leaves out provider_id of the methods, set by the
    # post-migration of payment, and payment_method_ids of the provider
    # (a one2many in v20)
    openupgrade.load_data(
        env,
        "payment_demo",
        "20.0.2.0/noupdate_changes.xml",
        xml_transformation_filename="20.0.2.0/noupdate_changes-transformation.xml",
    )
