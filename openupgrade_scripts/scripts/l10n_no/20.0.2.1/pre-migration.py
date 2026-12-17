# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade
from psycopg2.extras import Json


def res_partner_bronnoysund_number(env):
    """
    v20 computes the Bronnoysund number from additional_identifiers['NO_EN']
    and no longer stores it.
    Values failing the v20 check stay in the old column and are logged: v20
    validates the identifiers on every write of the partner.
    """
    cr = env.cr
    if not openupgrade.column_exists(
        cr, "res_partner", "l10n_no_bronnoysund_number"
    ) or not openupgrade.column_exists(cr, "res_partner", "additional_identifiers"):
        return
    cr.execute(
        """
        SELECT id, TRIM(l10n_no_bronnoysund_number),
            COALESCE(additional_identifiers, '{}'::jsonb)
        FROM res_partner
        WHERE NULLIF(TRIM(l10n_no_bronnoysund_number), '') IS NOT NULL
            AND NULLIF(TRIM(additional_identifiers->>'NO_EN'), '') IS NULL
        """
    )
    invalid = []
    for partner_id, value, identifiers in cr.fetchall():
        check = env["res.partner"]._validate_identifier("NO_EN", value)
        if not check["valid"]:
            invalid.append(partner_id)
            continue
        identifiers["NO_EN"] = check["value"]
        cr.execute(
            "UPDATE res_partner SET additional_identifiers = %s WHERE id = %s",
            (Json(identifiers), partner_id),
        )
    if invalid:
        openupgrade.logger.warning(
            "Partners %s keep an invalid number in l10n_no_bronnoysund_number, it is "
            "not copied to additional_identifiers",
            invalid,
        )


@openupgrade.migrate()
def migrate(env, version):
    res_partner_bronnoysund_number(env)
