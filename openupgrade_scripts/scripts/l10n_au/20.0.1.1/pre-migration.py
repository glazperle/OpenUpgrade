# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade


@openupgrade.migrate()
def migrate(env, version):
    # v20 keeps the BSB in the clearing number of the bank account, labelled
    # 'BSB' for Australian accounts
    if not openupgrade.column_exists(env.cr, "res_partner_bank", "aba_bsb"):
        return
    params = {
        "label": env.ref("base.clearing_label_au").id,
        "country": env.ref("base.au").id,
    }
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE res_partner_bank
        SET clearing_number = TRIM(aba_bsb),
            clearing_label_id = %(label)s,
            country_id = COALESCE(country_id, %(country)s)
        WHERE NULLIF(TRIM(aba_bsb), '') IS NOT NULL
            AND NULLIF(TRIM(clearing_number), '') IS NULL
            AND (country_id IS NULL OR country_id = %(country)s)
        """,
        params,
    )
    # accounts of another country keep the BSB in their notes
    env.cr.execute(
        """
        UPDATE res_partner_bank
        SET note = CONCAT_WS(E'\\n', NULLIF(note, ''), 'BSB: ' || TRIM(aba_bsb))
        WHERE NULLIF(TRIM(aba_bsb), '') IS NOT NULL
            AND NULLIF(TRIM(clearing_number), '') IS NULL
            AND country_id != %(country)s
        RETURNING id
        """,
        params,
    )
    ids = [row[0] for row in env.cr.fetchall()]
    if ids:
        openupgrade.logger.warning(
            "Bank accounts %s of another country had a BSB, it is in their notes",
            ids,
        )
