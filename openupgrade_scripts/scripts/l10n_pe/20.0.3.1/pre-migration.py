# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade

# pylint: disable=odoo-addons-relative-import
from odoo.addons.openupgrade_scripts.latam_identification import (
    move_identification_types,
)

# v19 identification types of l10n_pe and their v20 additional identifier;
# it_RUC is the tax id and stays in vat
_identification_types = {
    "it_DNI": "PE_DNI",
    "it_NDTD": "PE_NDTD",
    "it_DIC": "PE_DIC",
    "it_IDCR": "PE_IDCR",
    "it_TIN": "PE_TIN",
    "it_IN": "PE_IN",
    "it_TAM": "PE_TAM",
    "it_PTP": "PE_PTP",
    "it_SP": "PE_SP",
    "it_CPP": "PE_CPP",
}


def res_partner_bank_clearing_number(env):
    """
    The bank code of Peru was a field of res.bank, v20 has the clearing
    number of the bank account, labelled 'Bank Code' for Peru. A bank with
    this code is a bank of Peru: base copies its country to the account,
    which stays empty when the v19 bank had none.
    """
    if not openupgrade.column_exists(env.cr, "res_bank", "l10n_pe_edi_code"):
        return
    params = {
        "label": env.ref("base.clearing_label_pe").id,
        "country": env.ref("base.pe").id,
        "note_label": "Bank Code",
    }
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE res_partner_bank rpb
        SET clearing_number = TRIM(rb.l10n_pe_edi_code),
            clearing_label_id = %(label)s,
            country_id = COALESCE(rpb.country_id, %(country)s)
        FROM res_bank rb
        WHERE rpb.bank_id = rb.id
            AND NULLIF(TRIM(rb.l10n_pe_edi_code), '') IS NOT NULL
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
            %(note_label)s || ': ' || TRIM(rb.l10n_pe_edi_code)
        )
        FROM res_bank rb
        WHERE rpb.bank_id = rb.id
            AND NULLIF(TRIM(rb.l10n_pe_edi_code), '') IS NOT NULL
            AND NULLIF(TRIM(rpb.clearing_number), '') IS NULL
            AND rpb.country_id != %(country)s
        RETURNING rpb.id
        """,
        params,
    )
    ids = [row[0] for row in env.cr.fetchall()]
    if ids:
        openupgrade.logger.warning(
            "Bank accounts %s of another country had a bank with a Peruvian bank code, "
            "it is in their notes",
            ids,
        )


@openupgrade.migrate()
def migrate(env, version):
    move_identification_types(env, "l10n_pe", _identification_types)
    res_partner_bank_clearing_number(env)
