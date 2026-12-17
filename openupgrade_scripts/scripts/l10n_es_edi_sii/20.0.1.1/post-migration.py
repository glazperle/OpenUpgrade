# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade

# state of the v19 EDI document -> state of the v20 SII document
_states = {
    "sent": "accepted",
    "to_send": "to_send",
    "to_cancel": "to_cancel",
    "cancelled": "cancelled",
}


def sii_documents(env):
    """
    v19 sent invoices to the SII through account.edi.document (format es_sii),
    v20 keeps one l10n_es_edi_sii.document per sending and computes the SII
    state of the invoice from the last one. Without them every invoice would be
    'to send' again. Create one document per v19 EDI document, with the CSV of
    the invoice (also when a registered invoice waits for a modification, so
    v20 sends it as such) and the last error, then drop the EDI documents so
    that the obsolete format can be deleted at the end. The v19 JSON payload
    (a bare list) does not fit the v20 document, which builds it again
    """
    cr = env.cr
    edi_format = env.ref("l10n_es_edi_sii.edi_es_sii", raise_if_not_found=False)
    if not edi_format or not openupgrade.table_exists(cr, "account_edi_document"):
        return
    openupgrade.logged_query(
        cr,
        """
        INSERT INTO l10n_es_edi_sii_document (
            move_id, state, csv, response_message,
            create_uid, create_date, write_uid, write_date
        )
        SELECT edi.move_id, map.new,
            CASE WHEN map.new != 'cancelled' THEN move.l10n_es_edi_csv END,
            edi.error,
            edi.create_uid, edi.create_date, edi.write_uid, edi.write_date
        FROM account_edi_document edi
        JOIN account_move move ON move.id = edi.move_id
        JOIN unnest(%s::varchar[], %s::varchar[]) AS map(old, new)
            ON map.old = edi.state
        WHERE edi.edi_format_id = %s
            AND NOT EXISTS (
                SELECT 1 FROM l10n_es_edi_sii_document doc
                WHERE doc.move_id = edi.move_id
            )
        """,
        (list(_states), list(_states.values()), edi_format.id),
    )
    openupgrade.logged_query(
        cr,
        "DELETE FROM account_edi_document WHERE edi_format_id = %s",
        (edi_format.id,),
    )


@openupgrade.migrate()
def migrate(env, version):
    sii_documents(env)
