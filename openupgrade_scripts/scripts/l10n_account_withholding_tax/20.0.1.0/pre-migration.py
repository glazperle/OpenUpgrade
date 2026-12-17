# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade

_renamed_fields = [
    (
        "account.tax",
        "account_tax",
        "is_withholding_tax_on_payment",
        "is_withholding_tax",
    ),
]


def account_payment_withhold(env):
    """
    should_withhold_tax becomes the selection withhold: payments that withheld
    taxes also paid the rest ('withhold_pay'), 'withhold' (no payment) is new
    """
    cr = env.cr
    if not openupgrade.column_exists(cr, "account_payment", "should_withhold_tax"):
        return
    openupgrade.logged_query(
        cr, "ALTER TABLE account_payment ADD COLUMN IF NOT EXISTS withhold varchar"
    )
    openupgrade.logged_query(
        cr,
        """
        UPDATE account_payment
        SET withhold = CASE WHEN should_withhold_tax THEN 'withhold_pay'
            ELSE 'payment' END
        WHERE withhold IS NULL
        """,
    )


def account_tax_withholding(env):
    cr = env.cr
    if not openupgrade.column_exists(
        cr, "account_tax", "is_withholding_tax_on_payment"
    ):
        return
    if not openupgrade.column_exists(cr, "account_tax", "is_withholding_tax"):
        openupgrade.rename_fields(env, _renamed_fields)
        return
    # the new column exists already (second run): copy the flags
    openupgrade.logged_query(
        cr,
        """
        UPDATE account_tax SET is_withholding_tax = TRUE
        WHERE is_withholding_tax_on_payment AND NOT COALESCE(is_withholding_tax, FALSE)
        """,
    )


@openupgrade.migrate()
def migrate(env, version):
    account_tax_withholding(env)
    account_payment_withhold(env)
