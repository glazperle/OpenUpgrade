# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade


@openupgrade.migrate()
def migrate(env, version):
    # the TicketBAI refund reason (R1-R5) is the invoice type of the refund in v20
    if openupgrade.column_exists(env.cr, "account_move", "l10n_es_tbai_refund_reason"):
        openupgrade.logged_query(
            env.cr,
            """
            UPDATE account_move
            SET l10n_es_invoice_type = l10n_es_tbai_refund_reason
            WHERE l10n_es_tbai_refund_reason IS NOT NULL
                AND move_type IN ('out_refund', 'in_refund')
            """,
        )
