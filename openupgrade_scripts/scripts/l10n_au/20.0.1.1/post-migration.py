# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade

# pylint: disable=odoo-addons-relative-import
from odoo.addons.openupgrade_scripts.l10n_tax_tags import keep_shared_tax_tags


@openupgrade.migrate()
def migrate(env, version):
    # the dropped GST report shares its tags with the BAS reports, whose
    # formulas carry a sign ('-W4')
    keep_shared_tax_tags(env, "l10n_au")
