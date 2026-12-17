# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade


def payment_provider_allow_tokenization(env):
    """
    v20 adds tokenization to PayPal, and the module data allows it (see the
    noupdate changes). v19 offered no tokenization, hence no choice to keep:
    the other PayPal providers (copies for other companies) allow it as well.
    """
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE payment_provider SET allow_tokenization = TRUE
        WHERE code = 'paypal' AND NOT COALESCE(allow_tokenization, FALSE)
        """,
    )


@openupgrade.migrate()
def migrate(env, version):
    # the transformation leaves out provider_id of the methods, set by the
    # post-migration of payment
    openupgrade.load_data(
        env,
        "payment_paypal",
        "20.0.2.0/noupdate_changes.xml",
        xml_transformation_filename="20.0.2.0/noupdate_changes-transformation.xml",
    )
    # changes of the methods the analysis matched with another provider module
    openupgrade.load_data(
        env, "payment_paypal", "20.0.2.0/noupdate_changes-methods.xml"
    )
    payment_provider_allow_tokenization(env)
