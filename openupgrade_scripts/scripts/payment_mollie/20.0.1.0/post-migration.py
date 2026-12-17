# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade


def payment_provider_allow_tokenization(env):
    """
    v20 adds tokenization to Mollie, and the module data allows it (see the
    noupdate changes). v19 offered no tokenization, hence no choice to keep:
    the other Mollie providers (copies for other companies) allow it as well.
    """
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE payment_provider SET allow_tokenization = TRUE
        WHERE code = 'mollie' AND NOT COALESCE(allow_tokenization, FALSE)
        """,
    )


@openupgrade.migrate()
def migrate(env, version):
    openupgrade.load_data(env, "payment_mollie", "20.0.1.0/noupdate_changes.xml")
    # changes of the methods the analysis matched with another provider module
    openupgrade.load_data(
        env, "payment_mollie", "20.0.1.0/noupdate_changes-methods.xml"
    )
    payment_provider_allow_tokenization(env)
