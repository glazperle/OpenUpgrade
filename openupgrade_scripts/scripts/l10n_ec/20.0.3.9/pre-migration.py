# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade

# pylint: disable=odoo-addons-relative-import
from odoo.addons.openupgrade_scripts.latam_identification import (
    move_identification_types,
)

# v19 identification types of l10n_ec and their v20 additional identifier;
# ec_ruc is the tax id and stays in vat. v20 reports every other key as a
# foreign identification, like v19 did for the unknown type.
_identification_types = {
    "ec_dni": "EC_DNI",
    "ec_passport": "PASSPORT",
    "ec_unknown": "OTHER",
}


@openupgrade.migrate()
def migrate(env, version):
    move_identification_types(env, "l10n_ec", _identification_types)
