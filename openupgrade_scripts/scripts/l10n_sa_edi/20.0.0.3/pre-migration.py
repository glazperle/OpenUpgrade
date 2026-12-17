# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade
from psycopg2.extras import Json


def res_partner_identification(env):
    """
    v20 computes the additional identification scheme and number from
    additional_identifiers, with the key 'SA_<scheme>'. Values that fail the v20
    check stay in the old columns and are logged: v20 validates the identifiers
    on every write of the partner.
    """
    cr = env.cr
    if not openupgrade.column_exists(
        cr, "res_partner", "l10n_sa_edi_additional_identification_number"
    ):
        return
    cr.execute(
        """
        SELECT id, 'SA_' || l10n_sa_edi_additional_identification_scheme,
            TRIM(l10n_sa_edi_additional_identification_number),
            COALESCE(additional_identifiers, '{}'::jsonb)
        FROM res_partner
        WHERE NULLIF(TRIM(l10n_sa_edi_additional_identification_number), '')
                IS NOT NULL
            AND NULLIF(l10n_sa_edi_additional_identification_scheme, '') IS NOT NULL
        """
    )
    invalid = []
    for partner_id, key, value, identifiers in cr.fetchall():
        if (identifiers.get(key) or "").strip():
            continue
        check = env["res.partner"]._validate_identifier(key, value)
        if not check["valid"]:
            invalid.append(partner_id)
            continue
        identifiers[key] = check["value"]
        cr.execute(
            "UPDATE res_partner SET additional_identifiers = %s WHERE id = %s",
            (Json(identifiers), partner_id),
        )
    if invalid:
        openupgrade.logger.warning(
            "Partners %s keep an invalid additional identification in the old "
            "columns, it is not copied to additional_identifiers",
            invalid,
        )


def account_tax_exemption_reason(env):
    """The ZATCA exemption reason codes join the generic UBL exemption reason"""
    if not openupgrade.column_exists(
        env.cr, "account_tax", "l10n_sa_exemption_reason_code"
    ):
        return
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE account_tax
        SET ubl_cii_tax_exemption_reason_code = l10n_sa_exemption_reason_code
        WHERE l10n_sa_exemption_reason_code IS NOT NULL
            AND ubl_cii_tax_exemption_reason_code IS NULL
        """,
    )


@openupgrade.migrate()
def migrate(env, version):
    res_partner_identification(env)
    account_tax_exemption_reason(env)
