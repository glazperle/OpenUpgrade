# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade

# pylint: disable=odoo-addons-relative-import
from odoo.addons.openupgrade_scripts.latam_identification import (
    log_invalid_identifiers,
)

# v20 keys of the identification types moved in the pre-migration
_identification_types = {
    "it_ci": "UY_CI",
    "it_dni": "UY_DNI",
    "it_nie": "UY_NIE",
    "it_nife": "UY_NIFE",
    "it_other": "UY_OTR",
    "it_pass": "PASSPORT",
}


@openupgrade.migrate()
def migrate(env, version):
    log_invalid_identifiers(env, _identification_types)
