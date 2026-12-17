# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade


def res_partner_bank_clearing_number(env):
    """
    The ABM code of Mexican banks was a field of res.bank, v20 has the clearing
    number of the bank account, labelled 'ABM Code' for Mexico. A bank with
    this code is Mexican: base copies the country of the bank to the account,
    which stays empty when the v19 bank had none.
    """
    if not openupgrade.column_exists(env.cr, "res_bank", "l10n_mx_edi_code"):
        return
    params = {
        "label": env.ref("base.clearing_label_mx").id,
        "country": env.ref("base.mx").id,
        "note_label": "ABM Code",
    }
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE res_partner_bank rpb
        SET clearing_number = TRIM(rb.l10n_mx_edi_code),
            clearing_label_id = %(label)s,
            country_id = COALESCE(rpb.country_id, %(country)s)
        FROM res_bank rb
        WHERE rpb.bank_id = rb.id
            AND NULLIF(TRIM(rb.l10n_mx_edi_code), '') IS NOT NULL
            AND NULLIF(TRIM(rpb.clearing_number), '') IS NULL
            AND (rpb.country_id IS NULL OR rpb.country_id = %(country)s)
        """,
        params,
    )
    # accounts of another country keep the code in their notes
    env.cr.execute(
        """
        UPDATE res_partner_bank rpb
        SET note = CONCAT_WS(
            E'\\n',
            NULLIF(rpb.note, ''),
            %(note_label)s || ': ' || TRIM(rb.l10n_mx_edi_code)
        )
        FROM res_bank rb
        WHERE rpb.bank_id = rb.id
            AND NULLIF(TRIM(rb.l10n_mx_edi_code), '') IS NOT NULL
            AND NULLIF(TRIM(rpb.clearing_number), '') IS NULL
            AND rpb.country_id != %(country)s
        RETURNING rpb.id
        """,
        params,
    )
    ids = [row[0] for row in env.cr.fetchall()]
    if ids:
        openupgrade.logger.warning(
            "Bank accounts %s of another country had a bank with an ABM code, "
            "it is in their notes",
            ids,
        )


def _valid_clabe(clabe):
    """Whether clabe passes the checksum of validate_clabe in v20"""
    if len(clabe) != 18 or not clabe.isdigit():
        return False
    factors = [3, 7, 1]
    total = sum((int(clabe[i]) * factors[i % 3]) % 10 for i in range(17))
    return (10 - total % 10) % 10 == int(clabe[17])


def res_partner_bank_clabe(env):
    """
    v20 has no CLABE field: a CLABE is the account number of the bank account
    (account type 'clabe'). Where the v19 account number is no CLABE, a valid
    CLABE becomes the account number and the old number goes to the notes,
    unless the partner has an account with that number already; then, and for
    CLABEs that fail the checksum, the CLABE goes to the notes. Both cases are
    logged.
    """
    if not openupgrade.column_exists(env.cr, "res_partner_bank", "l10n_mx_edi_clabe"):
        return
    # only valid CLABEs (checksum as validate_clabe of v20) become account numbers
    env.cr.execute(
        """
        SELECT id, regexp_replace(l10n_mx_edi_clabe, '\\D', '', 'g')
        FROM res_partner_bank
        WHERE NULLIF(TRIM(l10n_mx_edi_clabe), '') IS NOT NULL
        """
    )
    valid_ids = [
        bank_id for bank_id, clabe in env.cr.fetchall() if _valid_clabe(clabe)
    ] or [0]
    env.cr.execute(
        """
        UPDATE res_partner_bank rpb
        SET note = CONCAT_WS(
                E'\\n',
                NULLIF(rpb.note, ''),
                'Account number (before the CLABE): ' || rpb.account_number
            ),
            account_number = TRIM(rpb.l10n_mx_edi_clabe),
            sanitized_account_number =
                regexp_replace(rpb.l10n_mx_edi_clabe, '\\D', '', 'g')
        WHERE rpb.id = ANY(%(valid_ids)s)
            AND regexp_replace(rpb.l10n_mx_edi_clabe, '\\D', '', 'g') ~ '^[0-9]{18}$'
            AND COALESCE(rpb.sanitized_account_number, '') !~ '^[0-9]{18}$'
            AND (rpb.country_id IS NULL OR rpb.country_id = %(country)s)
            AND NOT EXISTS (
                SELECT 1 FROM res_partner_bank other
                WHERE other.partner_id = rpb.partner_id
                    AND other.id != rpb.id
                    AND regexp_replace(rpb.l10n_mx_edi_clabe, '\\D', '', 'g') IN (
                        other.sanitized_account_number,
                        regexp_replace(
                            COALESCE(other.l10n_mx_edi_clabe, ''), '\\D', '', 'g'
                        )
                    )
            )
        RETURNING rpb.id
        """,
        {"country": env.ref("base.mx").id, "valid_ids": valid_ids},
    )
    moved = [row[0] for row in env.cr.fetchall()]
    if moved:
        openupgrade.logger.warning(
            "Bank accounts %s: the CLABE is the account number now, the former "
            "account number is in their notes",
            moved,
        )
    env.cr.execute(
        """
        UPDATE res_partner_bank rpb
        SET note = CONCAT_WS(
            E'\\n', NULLIF(rpb.note, ''), 'CLABE: ' || TRIM(rpb.l10n_mx_edi_clabe)
        )
        WHERE NULLIF(TRIM(rpb.l10n_mx_edi_clabe), '') IS NOT NULL
            AND regexp_replace(rpb.l10n_mx_edi_clabe, '\\D', '', 'g')
                != COALESCE(rpb.sanitized_account_number, '')
        RETURNING rpb.id
        """
    )
    kept = [row[0] for row in env.cr.fetchall()]
    if kept:
        openupgrade.logger.warning(
            "Bank accounts %s had a CLABE other than their account number, "
            "it is in their notes",
            kept,
        )


@openupgrade.migrate()
def migrate(env, version):
    res_partner_bank_clearing_number(env)
    res_partner_bank_clabe(env)
