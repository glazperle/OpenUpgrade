# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade

# pylint: disable=odoo-addons-relative-import
from odoo.addons.openupgrade_scripts.latam_identification import (
    log_invalid_identifiers,
)

# v20 keys of the identification types moved in the pre-migration
_identification_types = {
    "cpf": "BR_CN",
}


@openupgrade.migrate()
def migrate(env, version):
    log_invalid_identifiers(env, _identification_types)
