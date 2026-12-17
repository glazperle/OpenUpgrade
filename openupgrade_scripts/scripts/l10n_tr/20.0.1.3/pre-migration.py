# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade

# The tax offices moved from l10n_tr_nilvera_einvoice_extended (Enterprise in
# v20, apriori merges it into l10n_tr_nilvera_einvoice) to l10n_tr.
_old_modules = ("l10n_tr_nilvera_einvoice_extended", "l10n_tr_nilvera_einvoice")
_old_model = "l10n_tr_nilvera_einvoice_extended.tax.office"
_old_table = "l10n_tr_nilvera_einvoice_extended_tax_office"


def tax_office(env):
    """
    Rename the model and its table, so partners and companies keep their tax
    office (v20 adds a foreign key to l10n_tr_tax_office), and hand the data
    records, the menu and the fields over to l10n_tr
    """
    cr = env.cr
    if not openupgrade.table_exists(cr, _old_table) or openupgrade.table_exists(
        cr, "l10n_tr_tax_office"
    ):
        return
    openupgrade.rename_models(cr, [(_old_model, "l10n_tr.tax.office")])
    openupgrade.rename_tables(cr, [(_old_table, "l10n_tr_tax_office")])
    # one module after the other, so a name held by both is moved only once
    for old_module in _old_modules:
        openupgrade.logged_query(
            cr,
            """
            UPDATE ir_model_data imd
            SET module = 'l10n_tr',
                name = regexp_replace(
                    imd.name,
                    '^l10n_tr_nilvera_einvoice_extended_tax_office_',
                    'tax_office_'
                )
            WHERE imd.module = %(module)s
                AND (
                    imd.model = 'l10n_tr.tax.office'
                    OR imd.name = 'l10n_tr_menu_state_office_partner'
                )
                AND NOT EXISTS (
                    SELECT 1 FROM ir_model_data other
                    WHERE other.module = 'l10n_tr'
                        AND other.name = regexp_replace(
                            imd.name,
                            '^l10n_tr_nilvera_einvoice_extended_tax_office_',
                            'tax_office_'
                        )
                )
            """,
            {"module": old_module},
        )
    for old_module in _old_modules:
        for model in ("res.partner", "res.company", "res.users"):
            openupgrade.update_module_moved_fields(
                cr, model, ["l10n_tr_tax_office_id"], old_module, "l10n_tr"
            )
        openupgrade.update_module_moved_fields(
            cr,
            "l10n_tr.tax.office",
            ["code", "name", "state_code", "state_id"],
            old_module,
            "l10n_tr",
        )


@openupgrade.migrate()
def migrate(env, version):
    tax_office(env)
