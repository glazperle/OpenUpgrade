# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade


@openupgrade.migrate()
def migrate(env, version):
    # The intermediary bank was a res.bank (gone in v20) linked to the bank of
    # the account; v20 keeps its BIC on the bank account
    cr = env.cr
    if not openupgrade.column_exists(cr, "res_bank", "intermediary_bank_id"):
        return
    openupgrade.logged_query(
        cr,
        """
        UPDATE res_partner_bank rpb
        SET intermediary_bank_bic = intermediary.bic
        FROM res_bank bank
        JOIN res_bank intermediary ON intermediary.id = bank.intermediary_bank_id
        WHERE rpb.bank_id = bank.id
            AND NULLIF(TRIM(intermediary.bic), '') IS NOT NULL
            AND NULLIF(TRIM(rpb.intermediary_bank_bic), '') IS NULL
        """,
    )
