# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade


@openupgrade.migrate()
def migrate(env, version):
    # The bank of a third party check (res.bank, gone in v20) becomes a bank
    # account of the check partner at that bank. The v20 compute took the first
    # bank account of the partner; a check without a v19 bank, or without an
    # account at that bank, keeps no bank account rather than a wrong one.
    cr = env.cr
    if not openupgrade.column_exists(cr, "l10n_latam_check", "bank_id"):
        return
    openupgrade.logged_query(
        cr,
        """
        UPDATE l10n_latam_check chk
        SET bank_account_id = (
            SELECT rpb.id
            FROM account_payment pay
            JOIN res_partner p ON p.id = pay.partner_id
            JOIN res_partner_bank rpb ON rpb.partner_id = p.commercial_partner_id
                OR rpb.partner_id = p.id
            WHERE pay.id = chk.payment_id AND rpb.bank_id = chk.bank_id
            ORDER BY rpb.partner_id = p.id DESC, rpb.sequence, rpb.id
            LIMIT 1
        )
        WHERE chk.bank_id IS NOT NULL OR chk.bank_account_id IS NOT NULL
        """,
    )
