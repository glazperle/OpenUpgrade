# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade

# pylint: disable=odoo-addons-relative-import
from odoo.addons.openupgrade_scripts.latam_identification import (
    move_identification_types,
)

# v19 identification types of l10n_br and their v20 additional identifier;
# cnpj is the tax id and stays in vat
_identification_types = {
    "cpf": "BR_CN",
}


@openupgrade.migrate()
def migrate(env, version):
    move_identification_types(env, "l10n_br", _identification_types)
