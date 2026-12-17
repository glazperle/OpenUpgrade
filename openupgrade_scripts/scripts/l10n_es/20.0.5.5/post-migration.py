# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade

# v20 drops the products for the VAT valuation of import declarations (DUA)
_dua_products = [
    "l10n_es.product_dua_valuation_4",
    "l10n_es.product_dua_valuation_10",
    "l10n_es.product_dua_valuation_21",
]


def account_move_invoice_type(env):
    """
    v20 computes the invoice type (F1, F2, R1-R5, ...) when the column is
    created. Keep what v19 knew: simplified invoices and refunds stay simplified
    (F2/R5), posted and cancelled customer documents that v19 did not mark
    simplified stay F1/R4 even if the partner data of today would make them simplified
    """
    cr = env.cr
    if not openupgrade.column_exists(cr, "account_move", "l10n_es_is_simplified"):
        return
    openupgrade.logged_query(
        cr,
        """
        UPDATE account_move
        SET l10n_es_invoice_type = CASE
            WHEN move_type IN ('out_refund', 'in_refund') THEN 'R5' ELSE 'F2' END
        WHERE l10n_es_is_simplified
            AND move_type IN (
                'out_invoice', 'out_refund', 'in_invoice', 'in_refund',
                'out_receipt', 'in_receipt'
            )
            AND l10n_es_invoice_type IS DISTINCT FROM CASE
                WHEN move_type IN ('out_refund', 'in_refund') THEN 'R5' ELSE 'F2' END
        """,
    )
    openupgrade.logged_query(
        cr,
        """
        UPDATE account_move
        SET l10n_es_invoice_type = CASE
            WHEN move_type = 'out_refund' THEN 'R4' ELSE 'F1' END
        WHERE state != 'draft'
            AND NOT COALESCE(l10n_es_is_simplified, FALSE)
            AND move_type IN ('out_invoice', 'out_refund')
            AND l10n_es_invoice_type IN ('F2', 'R5')
        """,
    )


def dua_products(env):
    """
    Keep the products that entries use (with their templates, so that Odoo
    does not try to delete them at the end), delete the others
    """
    names = [xmlid.split(".")[1] for xmlid in _dua_products]
    openupgrade.set_xml_ids_noupdate_value(
        env, "l10n_es", names + [f"{name}_product_template" for name in names], True
    )
    for xmlid in _dua_products:
        product = env.ref(xmlid, raise_if_not_found=False)
        if not product:
            continue
        env.cr.execute(
            "SELECT 1 FROM account_move_line WHERE product_id = %s LIMIT 1",
            (product.id,),
        )
        if env.cr.fetchone():
            openupgrade.message(
                env.cr,
                "l10n_es",
                "product_product",
                False,
                "Keeping %s, journal items use it",
                xmlid,
            )
            continue
        openupgrade.delete_records_safely_by_xml_id(env, [xmlid])


@openupgrade.migrate()
def migrate(env, version):
    account_move_invoice_type(env)
    dua_products(env)
