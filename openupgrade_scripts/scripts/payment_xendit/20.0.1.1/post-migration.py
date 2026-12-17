# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade


def payment_method_kfh_code(env):
    """
    The code of the KFH method is lowercase in v20 (kfh). The noupdate changes
    rename the method of the provider of the module data; rename the methods
    of its copies (other companies) as well, so that they keep matching it.
    """
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE payment_method pm
        SET code = 'kfh'
        FROM payment_provider pp
        WHERE pp.id = pm.provider_id AND pp.code = 'xendit' AND pm.code = 'KFH'
            AND NOT EXISTS (
                SELECT 1 FROM payment_method x
                WHERE x.provider_id = pm.provider_id AND x.code = 'kfh'
            )
        """,
    )


@openupgrade.migrate()
def migrate(env, version):
    # the transformation leaves out provider_id of the methods, set by the
    # post-migration of payment
    openupgrade.load_data(
        env,
        "payment_xendit",
        "20.0.1.1/noupdate_changes.xml",
        xml_transformation_filename="20.0.1.1/noupdate_changes-transformation.xml",
    )
    # changes of the methods the analysis matched with another provider module
    openupgrade.load_data(
        env, "payment_xendit", "20.0.1.1/noupdate_changes-methods.xml"
    )
    payment_method_kfh_code(env)
