# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade

# pylint: disable=odoo-addons-relative-import
from odoo.addons.openupgrade_scripts.latam_identification import (
    move_identification_types,
)

# v19 identification types of l10n_co and their v20 additional identifier;
# rut (NIT) and external_id (NIT of another country) are tax ids and stay in
# vat
_identification_types = {
    "national_citizen_id": "CO_CC",
    "civil_registration": "CO_RC",
    "id_card": "CO_TI",
    "foreign_colombian_card": "CO_TE",
    "foreign_resident_card": "CO_CE",
    "residence_document": "CO_PEP",
    "niup_id": "CO_NIUP",
    "48": "CO_PPT",
}


@openupgrade.migrate()
def migrate(env, version):
    move_identification_types(env, "l10n_co", _identification_types)
