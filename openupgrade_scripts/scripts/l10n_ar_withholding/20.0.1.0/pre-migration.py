# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade

# v20 builds the Argentinian withholdings on l10n_account_withholding_tax
_renamed_fields = [
    (
        "account.tax",
        "account_tax",
        "l10n_ar_tax_type",
        "l10n_ar_withholding_tax_type",
    ),
]


def account_tax_withholding(env):
    """
    v19 withholding taxes had no use (type_tax_use 'none') and a payment type
    (kept when a user changed the use, so only taxes without use count);
    v20 marks them as withholding taxes of sales (customer payments) or
    purchases (vendor payments), with a negative amount like the generic
    withholding taxes. The sequence moves to the generic field.
    """
    cr = env.cr
    if not openupgrade.column_exists(
        cr, "account_tax", "l10n_ar_withholding_payment_type"
    ):
        return
    openupgrade.logged_query(
        cr,
        "ALTER TABLE account_tax ADD COLUMN IF NOT EXISTS is_withholding_tax boolean",
    )
    openupgrade.logged_query(
        cr,
        "ALTER TABLE account_tax "
        "ADD COLUMN IF NOT EXISTS withholding_sequence_id integer",
    )
    openupgrade.logged_query(
        cr,
        """
        UPDATE account_tax
        SET type_tax_use = CASE l10n_ar_withholding_payment_type
                WHEN 'customer' THEN 'sale' ELSE 'purchase' END,
            is_withholding_tax = TRUE,
            amount = -abs(amount),
            withholding_sequence_id = COALESCE(
                withholding_sequence_id, l10n_ar_withholding_sequence_id
            )
        WHERE l10n_ar_withholding_payment_type IN ('customer', 'supplier')
            AND type_tax_use = 'none'
        """,
    )


def res_company_tax_base_account(env):
    """The tax base account of the withholdings is the generic one in v20"""
    cr = env.cr
    if not openupgrade.column_exists(cr, "res_company", "l10n_ar_tax_base_account_id"):
        return
    openupgrade.logged_query(
        cr,
        "ALTER TABLE res_company "
        "ADD COLUMN IF NOT EXISTS withholding_tax_base_account_id integer",
    )
    openupgrade.logged_query(
        cr,
        """
        UPDATE res_company
        SET withholding_tax_base_account_id = l10n_ar_tax_base_account_id
        WHERE withholding_tax_base_account_id IS NULL
            AND l10n_ar_tax_base_account_id IS NOT NULL
        """,
    )


@openupgrade.migrate()
def migrate(env, version):
    if openupgrade.column_exists(
        env.cr, "account_tax", "l10n_ar_tax_type"
    ) and not openupgrade.column_exists(
        env.cr, "account_tax", "l10n_ar_withholding_tax_type"
    ):
        openupgrade.rename_fields(env, _renamed_fields)
    account_tax_withholding(env)
    res_company_tax_base_account(env)
