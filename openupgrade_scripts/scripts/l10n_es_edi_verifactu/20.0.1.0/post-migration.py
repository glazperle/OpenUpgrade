# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade

# Veri*Factu regime key of v19 -> VAT regime code of v20
_regime_codes = {
    "01": "01",
    "02": "02_sale",
    "08": "08",
    "11": "11_vf",
    "17_iva": "17",
    "18_iva": "18_iva",
    "19_iva": "19_iva",
    "20_iva": "20",
    "17_igic": "17_igic_sale",
}


def account_move_regime_and_refund_reason(env):
    """
    The regime key and the refund reason of v19 become the VAT regime code and
    the invoice type of l10n_es
    """
    cr = env.cr
    if openupgrade.column_exists(
        cr, "account_move", "l10n_es_edi_verifactu_clave_regimen"
    ):
        openupgrade.logged_query(
            cr,
            """
            UPDATE account_move move
            SET l10n_es_regime_code = map.new
            FROM unnest(%s::varchar[], %s::varchar[]) AS map(old, new)
            WHERE move.l10n_es_edi_verifactu_clave_regimen = map.old
                AND move.l10n_es_regime_code IS DISTINCT FROM map.new
            """,
            (list(_regime_codes), list(_regime_codes.values())),
        )
    if openupgrade.column_exists(
        cr, "account_move", "l10n_es_edi_verifactu_refund_reason"
    ):
        openupgrade.logged_query(
            cr,
            """
            UPDATE account_move
            SET l10n_es_invoice_type = l10n_es_edi_verifactu_refund_reason
            WHERE l10n_es_edi_verifactu_refund_reason IS NOT NULL
                AND move_type IN ('out_refund', 'in_refund')
            """,
        )


def verifactu_issuer(env):
    """
    The document chain and the time of the next batch were fields of the
    company, v20 keeps them per issuer (company and obligado). Create the issuer
    of the company itself, which issued all v19 documents
    """
    cr = env.cr
    if not openupgrade.column_exists(
        cr, "res_company", "l10n_es_edi_verifactu_chain_sequence_id"
    ):
        return
    cr.execute(
        """
        SELECT id, partner_id, l10n_es_edi_verifactu_chain_sequence_id,
            l10n_es_edi_verifactu_next_batch_time
        FROM res_company
        WHERE l10n_es_edi_verifactu_chain_sequence_id IS NOT NULL
            OR l10n_es_edi_verifactu_next_batch_time IS NOT NULL
        """
    )
    Issuer = env["l10n_es_edi_verifactu.issuer"].sudo()
    for company_id, partner_id, sequence_id, next_batch_time in cr.fetchall():
        if Issuer.search_count(
            [("company_id", "=", company_id), ("obligado_partner_id", "=", partner_id)]
        ):
            continue
        Issuer.create(
            {
                "company_id": company_id,
                "obligado_partner_id": partner_id,
                "chain_sequence_id": sequence_id,
                "next_batch_time": next_batch_time,
            }
        )


@openupgrade.migrate()
def migrate(env, version):
    account_move_regime_and_refund_reason(env)
    verifactu_issuer(env)
