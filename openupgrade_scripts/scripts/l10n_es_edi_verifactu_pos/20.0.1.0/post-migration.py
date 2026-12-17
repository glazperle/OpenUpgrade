# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade


@openupgrade.migrate()
def migrate(env, version):
    # the Veri*Factu refund reason (R1-R5) of the order is its invoice type in v20
    if openupgrade.column_exists(
        env.cr, "pos_order", "l10n_es_edi_verifactu_refund_reason"
    ):
        openupgrade.logged_query(
            env.cr,
            """
            UPDATE pos_order
            SET l10n_es_invoice_type = l10n_es_edi_verifactu_refund_reason
            WHERE l10n_es_edi_verifactu_refund_reason IS NOT NULL
                AND l10n_es_invoice_type IS NULL
            """,
        )
