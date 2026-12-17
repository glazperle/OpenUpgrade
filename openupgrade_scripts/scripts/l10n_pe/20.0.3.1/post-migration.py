# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade

# pylint: disable=odoo-addons-relative-import
from odoo.addons.openupgrade_scripts.latam_identification import (
    log_invalid_identifiers,
)

# v20 keys of the identification types moved in the pre-migration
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


@openupgrade.migrate()
def migrate(env, version):
    log_invalid_identifiers(env, _identification_types)
