# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade


def payment_provider_redirect_form(env):
    """
    payment_custom.redirect_form is gone in v20, the custom providers use
    payment.generic_redirect_form. The provider records are noupdate, so point
    them to the new view here; otherwise the obsolete view cannot be deleted
    (payment_provider_redirect_form_view_id_fkey).
    """
    old_view = env.ref("payment_custom.redirect_form", raise_if_not_found=False)
    new_view = env.ref("payment.generic_redirect_form", raise_if_not_found=False)
    if not old_view or not new_view:
        return
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE payment_provider
        SET redirect_form_view_id = %(new)s
        WHERE redirect_form_view_id = %(old)s
        """,
        {"new": new_view.id, "old": old_view.id},
    )


def payment_provider_transfer_is_live(env):
    """
    The transformation leaves is_live of the transfer provider out of the noupdate
    changes: the post-migration of payment derives it from the v19 state, so a
    provider in test mode stays in test mode. The disabled transfer providers
    (archived in v20, also the copies for other companies) get the value of the
    v20 data, so that they are live once unarchived, as in a new database.
    """
    transfer = env.ref("payment.payment_provider_transfer", raise_if_not_found=False)
    if not transfer or not openupgrade.column_exists(
        env.cr, "payment_provider", "state"
    ):
        return
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE payment_provider pp SET is_live = TRUE
        FROM payment_provider data_provider
        WHERE data_provider.id = %s
            AND pp.code = data_provider.code
            AND pp.custom_mode IS NOT DISTINCT FROM data_provider.custom_mode
            AND COALESCE(pp.state, 'disabled') = 'disabled'
        """,
        (transfer.id,),
    )
    env["payment.provider"].invalidate_model(["is_live"])


@openupgrade.migrate()
def migrate(env, version):
    # the transformation leaves out pending_msg, is_live and payment_method_ids of
    # the transfer provider: the message holds the payment details users enter,
    # the post-migration of payment derives is_live from the v19 state, and the
    # methods are linked through provider_id in v20. So is provider_id of the wire
    # transfer method: the post-migration of payment gives every transfer provider
    # its own record, moving it would leave one without method.
    openupgrade.load_data(
        env,
        "payment_custom",
        "20.0.2.0/noupdate_changes.xml",
        xml_transformation_filename="20.0.2.0/noupdate_changes-transformation.xml",
    )
    payment_provider_transfer_is_live(env)
    payment_provider_redirect_form(env)
