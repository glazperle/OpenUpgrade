# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade

# pylint: disable=odoo-addons-relative-import
from odoo.addons.openupgrade_scripts.latam_identification import (
    move_identification_types,
)

# v19 identification types of l10n_uy and their v20 additional identifier;
# it_rut is the tax id and stays in vat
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
    # v20 drops the partner of the tax office (DGI); it may be the partner of
    # entries and taxes, keep it
    openupgrade.set_xml_ids_noupdate_value(env, "l10n_uy", ["partner_dgi"], True)
    move_identification_types(env, "l10n_uy", _identification_types)
