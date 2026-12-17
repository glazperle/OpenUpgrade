# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade
from psycopg2.extras import Json


def res_partner_tku(env):
    """v20 keeps the TKU (branch number) in additional_identifiers['ID_TKU']"""
    cr = env.cr
    if not openupgrade.column_exists(cr, "res_partner", "l10n_id_tku"):
        return
    cr.execute(
        """
        SELECT id, TRIM(l10n_id_tku), COALESCE(additional_identifiers, '{}'::jsonb)
        FROM res_partner
        WHERE NULLIF(TRIM(l10n_id_tku), '') IS NOT NULL
            AND NULLIF(TRIM(additional_identifiers->>'ID_TKU'), '') IS NULL
        """
    )
    for partner_id, value, identifiers in cr.fetchall():
        identifiers["ID_TKU"] = env["res.partner"]._validate_identifier(
            "ID_TKU", value
        )["value"]
        cr.execute(
            "UPDATE res_partner SET additional_identifiers = %s WHERE id = %s",
            (Json(identifiers), partner_id),
        )


def res_partner_nik(env):
    """
    v20 drops the NIK field; the e-Faktur takes the NIK from the buyer document
    number when the document type is NIK. Fill that number where it is empty.
    """
    if not openupgrade.column_exists(env.cr, "res_partner", "l10n_id_nik"):
        return
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE res_partner
        SET l10n_id_buyer_document_number = TRIM(l10n_id_nik)
        WHERE l10n_id_buyer_document_type = 'NIK'
            AND NULLIF(TRIM(l10n_id_nik), '') IS NOT NULL
            AND NULLIF(TRIM(l10n_id_buyer_document_number), '') IS NULL
        """,
    )


@openupgrade.migrate()
def migrate(env, version):
    res_partner_tku(env)
    res_partner_nik(env)
