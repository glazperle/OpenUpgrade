# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade


@openupgrade.migrate()
def migrate(env, version):
    # The ETA code of variants becomes company dependent (jsonb); keep the v19
    # value aside, post-migration fills the new column
    if openupgrade.column_exists(
        env.cr, "product_product", "l10n_eg_eta_code"
    ) and not openupgrade.column_exists(
        env.cr, "product_product", openupgrade.get_legacy_name("l10n_eg_eta_code")
    ):
        openupgrade.rename_columns(
            env.cr,
            {
                "product_product": [
                    (
                        "l10n_eg_eta_code",
                        openupgrade.get_legacy_name("l10n_eg_eta_code"),
                    )
                ]
            },
        )
