# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade
from psycopg2 import sql

# withholding tax journal items of posted v19 payments, one withholding line
# each. The base is the amount in payment currency of the base item of the
# entry carrying the tax (v19 creates one per base amount), else the tax base
# amount converted at the rate of the tax item.
_WITHHOLDINGS = """
    SELECT
        pay.id AS payment_id, aml.company_id, aml.tax_line_id AS tax_id,
        aml.name,
        COALESCE(
            (
                SELECT abs(base.amount_currency)
                FROM account_move_line base
                JOIN account_move_line_account_tax_rel rel
                    ON rel.account_move_line_id = base.id
                WHERE base.move_id = aml.move_id
                    AND rel.account_tax_id = aml.tax_line_id
                ORDER BY base.id
                LIMIT 1
            ),
            abs(aml.tax_base_amount) * CASE
                WHEN COALESCE(aml.balance, 0) = 0 THEN 1
                ELSE abs(aml.amount_currency / aml.balance) END
        ) AS base_amount,
        abs(aml.amount_currency) AS amount,
        COALESCE(
            company.withholding_tax_base_account_id,
            (
                SELECT base.account_id
                FROM account_move_line base
                JOIN account_move_line_account_tax_rel rel
                    ON rel.account_move_line_id = base.id
                WHERE base.move_id = aml.move_id
                    AND rel.account_tax_id = aml.tax_line_id
                ORDER BY base.id
                LIMIT 1
            )
        ) AS account_id,
        CASE WHEN NULLIF(aml.name, '') IS NULL THEN 'not_defined'
            ELSE 'given_by_name' END AS placeholder_type,
        aml.create_uid, aml.create_date, aml.write_uid, aml.write_date
    FROM account_payment pay
    JOIN account_move move ON move.id = pay.move_id
    JOIN account_move_line aml ON aml.move_id = move.id
    JOIN account_tax tax ON tax.id = aml.tax_line_id
    JOIN res_company company ON company.id = aml.company_id
    WHERE move.state = 'posted'
        AND tax.is_withholding_tax
        AND tax.l10n_ar_withholding_payment_type IN ('customer', 'supplier')
        AND NOT EXISTS (
            SELECT 1 FROM account_payment_withholding_line wl
            WHERE wl.payment_id = pay.id
        )
"""


def account_payment_withholding_line(env):
    """
    v19 kept the withholdings of a payment only as journal items of its entry:
    one tax item per withholding (number in the label) and base items on the
    tax base account of the company. v20 keeps them as withholding lines of
    the payment and builds the journal items from them. Create the withholding
    lines of the posted payments; the journal items stay as they are. Draft
    payments are left alone: v20 would add the withholding items a second time
    when posting them. A payment with a withholding without tax base account
    gets no withholding lines at all.
    """
    cr = env.cr
    cr.execute(
        sql.SQL(
            "SELECT array_agg(DISTINCT payment_id) FROM ({}) w WHERE account_id IS NULL"
        ).format(sql.SQL(_WITHHOLDINGS))
    )
    missing = cr.fetchone()[0] or []
    if missing:
        openupgrade.logger.warning(
            "payments %s: withholdings without tax base account, no withholding "
            "lines created",
            missing,
        )
    openupgrade.logged_query(
        cr,
        sql.SQL(
            """
            INSERT INTO account_payment_withholding_line (
                payment_id, company_id, tax_id, name, base_amount, amount,
                account_id, placeholder_type, previous_placeholder_type,
                create_uid, create_date, write_uid, write_date
            )
            SELECT
                payment_id, company_id, tax_id, name, base_amount, amount,
                account_id, placeholder_type, placeholder_type,
                create_uid, create_date, write_uid, write_date
            FROM ({}) w
            WHERE NOT payment_id = ANY(%s)
            """
        ).format(sql.SQL(_WITHHOLDINGS)),
        (missing,),
    )
    # these payments withheld taxes and paid the rest
    openupgrade.logged_query(
        cr,
        """
        UPDATE account_payment pay
        SET withhold = 'withhold_pay'
        WHERE withhold IS DISTINCT FROM 'withhold_pay'
            AND EXISTS (
                SELECT 1 FROM account_payment_withholding_line wl
                WHERE wl.payment_id = pay.id
            )
        """,
    )


@openupgrade.migrate()
def migrate(env, version):
    if openupgrade.column_exists(
        env.cr, "account_tax", "l10n_ar_withholding_payment_type"
    ) and openupgrade.table_exists(env.cr, "account_payment_withholding_line"):
        account_payment_withholding_line(env)
