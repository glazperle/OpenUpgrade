# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade


def pos_payment_method_type_online(env):
    """
    pos.payment.method#is_online_payment is gone, online payment methods are the
    ones of type 'online' now. In v19 the computed type of these methods was
    'online' already, but the stored type the point_of_sale migration fills is
    based on the journal, and online payment methods have none
    """
    if not openupgrade.column_exists(env.cr, "pos_payment_method", "is_online_payment"):
        return
    openupgrade.add_columns(
        env,
        [("pos.payment.method", "type", "selection", None, "pos_payment_method")],
    )
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE pos_payment_method
        SET type='online'
        WHERE is_online_payment AND type IS DISTINCT FROM 'online'
        """,
    )


@openupgrade.migrate()
def migrate(env, version):
    pos_payment_method_type_online(env)
