# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade


@openupgrade.migrate()
def migrate(env, version):
    # vat_label of Pakistan, set by a new noupdate data file of l10n_pk
    openupgrade.load_data(env, "l10n_pk", "20.0.1.1/noupdate_changes.xml")
