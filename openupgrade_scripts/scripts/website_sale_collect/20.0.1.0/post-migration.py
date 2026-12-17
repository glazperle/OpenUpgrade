# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade
from psycopg2 import sql


def payment_provider_on_site_is_live(env):
    """
    The transformation leaves is_live of the pay on site provider out of the
    noupdate changes: the post-migration of payment derives it from the v19 state,
    so a provider in test mode stays in test mode. The disabled providers of this
    kind (archived in v20, e.g. the copies for other companies) get the value of
    the v20 data instead, so that they are live once unarchived, as in a new
    database
    """
    provider = env.ref(
        "website_sale_collect.payment_provider_on_site", raise_if_not_found=False
    )
    cr = env.cr
    if not provider or not openupgrade.column_exists(cr, "payment_provider", "state"):
        return
    same_kind = sql.SQL("pp.id = data_provider.id")
    if openupgrade.column_exists(cr, "payment_provider", "custom_mode"):
        same_kind = sql.SQL(
            "pp.code = data_provider.code"
            " AND pp.custom_mode IS NOT DISTINCT FROM data_provider.custom_mode"
        )
    openupgrade.logged_query(
        cr,
        sql.SQL(
            """
            UPDATE payment_provider pp SET is_live = TRUE
            FROM payment_provider data_provider
            WHERE data_provider.id = %s AND {}
                AND COALESCE(pp.state, 'disabled') = 'disabled'
            """
        ).format(same_kind),
        (provider.id,),
    )
    env["payment.provider"].invalidate_model(["is_live"])


@openupgrade.migrate()
def migrate(env, version):
    openupgrade.load_data(
        env,
        "website_sale_collect",
        "20.0.1.0/noupdate_changes.xml",
        xml_transformation_filename="20.0.1.0/noupdate_changes-transformation.xml",
    )
    payment_provider_on_site_is_live(env)
