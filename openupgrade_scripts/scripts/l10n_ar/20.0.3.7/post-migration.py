# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade

# pylint: disable=odoo-addons-relative-import
from odoo.addons.openupgrade_scripts.latam_identification import (
    log_invalid_identifiers,
)


def noupdate_partners(env):
    """
    The changes of noupdate_changes.xml without is_company (computed from the
    CUIT in v20), applied only to the partners that still exist
    """
    final_consumer = env.ref("l10n_ar.par_cfa", raise_if_not_found=False)
    if final_consumer and not final_consumer.additional_identifiers:
        final_consumer.additional_identifiers = {"AR_SIGD": "0"}
    tax_office = env.ref("l10n_ar.partner_afip", raise_if_not_found=False)
    if tax_office and not tax_office.country_id:
        tax_office.country_id = env.ref("base.ar")


_keys = {
    "dni": "AR_DNI",
    "cuil": "AR_CUIL",
    "ci": "AR_CI",
    "sigd": "AR_SIGD",
    "cpf": "AR_CPF",
    "cdi": "AR_CDI",
    "le": "AR_LE",
    "lc": "AR_LC",
    "et": "AR_ET",
    "an": "AR_AN",
    "cibar": "AR_CIBAR",
    "cdm": "AR_CDM",
    "upapp": "AR_UPAPP",
}


@openupgrade.migrate()
def migrate(env, version):
    noupdate_partners(env)
    log_invalid_identifiers(env, _keys)
