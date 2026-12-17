# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade

# pylint: disable=odoo-addons-relative-import
from odoo.addons.openupgrade_scripts.latam_identification import (
    move_identification_types,
)

# v19 identification types of l10n_cl and their v20 additional identifier;
# it_RUT is the tax id and stays in vat. it_DNI was the identity card of
# foreigners, v20 has no own key for it.
_identification_types = {
    "it_RUN": "CL_RUN",
    "it_DNI": "OTHER",
}


def res_partner_bank_clearing_number(env):
    """
    The bank code of Chile was a field of res.bank, v20 has the clearing
    number of the bank account, labelled 'SBIF Code' for Chile. A bank with
    this code is a bank of Chile: base copies its country to the account,
    which stays empty when the v19 bank had none.
    """
    if not openupgrade.column_exists(env.cr, "res_bank", "l10n_cl_sbif_code"):
        return
    params = {
        "label": env.ref("base.clearing_label_cl").id,
        "country": env.ref("base.cl").id,
        "note_label": "SBIF Code",
    }
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE res_partner_bank rpb
        SET clearing_number = TRIM(rb.l10n_cl_sbif_code),
            clearing_label_id = %(label)s,
            country_id = COALESCE(rpb.country_id, %(country)s)
        FROM res_bank rb
        WHERE rpb.bank_id = rb.id
            AND NULLIF(TRIM(rb.l10n_cl_sbif_code), '') IS NOT NULL
            AND NULLIF(TRIM(rpb.clearing_number), '') IS NULL
            AND (rpb.country_id IS NULL OR rpb.country_id = %(country)s)
        """,
        params,
    )
    # accounts of another country keep the code in their notes
    env.cr.execute(
        """
        UPDATE res_partner_bank rpb
        SET note = CONCAT_WS(
            E'\\n',
            NULLIF(rpb.note, ''),
            %(note_label)s || ': ' || TRIM(rb.l10n_cl_sbif_code)
        )
        FROM res_bank rb
        WHERE rpb.bank_id = rb.id
            AND NULLIF(TRIM(rb.l10n_cl_sbif_code), '') IS NOT NULL
            AND NULLIF(TRIM(rpb.clearing_number), '') IS NULL
            AND rpb.country_id != %(country)s
        RETURNING rpb.id
        """,
        params,
    )
    ids = [row[0] for row in env.cr.fetchall()]
    if ids:
        openupgrade.logger.warning(
            "Bank accounts %s of another country had a bank with an SBIF code, "
            "it is in their notes",
            ids,
        )


@openupgrade.migrate()
def migrate(env, version):
    move_identification_types(env, "l10n_cl", _identification_types)
    res_partner_bank_clearing_number(env)
