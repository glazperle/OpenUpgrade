# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade

# pylint: disable=odoo-addons-relative-import
from odoo.addons.openupgrade_scripts.latam_identification import (
    log_invalid_identifiers,
)

# v20 keys of the identification types moved in the pre-migration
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
    log_invalid_identifiers(env, _identification_types)
