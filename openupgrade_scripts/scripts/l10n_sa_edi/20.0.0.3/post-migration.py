# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade


def zatca_documents(env):
    """
    v19 sent invoices through account.edi.document (format sa_zatca) and kept
    the chain index on the invoice. v20 has one l10n_sa_edi.document per
    invoice holding the state, the submitted XML and the chain index; without
    it the submitted invoices look unsent and can be reset to draft. Create the
    documents of the posted invoices, with one log line each so the test flag
    of the invoices is right. Invoices that are not posted get their document
    when v20 sends them, like after a reset to draft.

    A v19 timeout (still to send, chain index kept) has no stored XML, which
    v20 needs to resend an 'unknown' document; it becomes 'to_send' without
    chain index, so v20 submits it again with a new index.
    """
    cr = env.cr
    if not openupgrade.column_exists(
        cr, "account_move", "l10n_sa_chain_index"
    ) or not openupgrade.table_exists(cr, "account_edi_document"):
        return
    edi_format = env.ref("l10n_sa_edi.edi_sa_zatca", raise_if_not_found=False)
    cr.execute(
        """
        SELECT array_agg(move.id ORDER BY move.id)
        FROM account_move move
        JOIN account_edi_document edi
            ON edi.move_id = move.id AND edi.edi_format_id = %s
        WHERE move.state = 'posted'
            AND edi.state = 'to_send'
            AND COALESCE(move.l10n_sa_chain_index, 0) != 0
        """,
        (edi_format.id if edi_format else None,),
    )
    timeouts = cr.fetchone()[0]
    if timeouts:
        openupgrade.logger.warning(
            "ZATCA did not confirm invoices %s in v19 (timeout); v20 submits them "
            "again with a new chain index. Submit them again in v19 before the "
            "upgrade, or check with ZATCA that the first submission was lost",
            timeouts,
        )
    openupgrade.logged_query(
        cr,
        """
        INSERT INTO l10n_sa_edi_document (
            res_model, res_id, company_id, journal_id, state, message,
            attachment_id, l10n_sa_chain_index,
            create_uid, create_date, write_uid, write_date
        )
        SELECT
            'account.move', move.id, move.company_id, move.journal_id,
            CASE
                WHEN edi.state = 'to_send' THEN 'to_send'
                WHEN edi.blocking_level = 'warning' AND edi.error IS NOT NULL
                    THEN 'warning'
                ELSE 'accepted'
            END,
            CASE WHEN edi.error IS NOT NULL
                THEN jsonb_build_object('en_US', edi.error) END,
            edi.attachment_id,
            CASE WHEN edi.state IS DISTINCT FROM 'to_send'
                THEN NULLIF(move.l10n_sa_chain_index, 0) END,
            move.create_uid, move.create_date, move.write_uid, move.write_date
        FROM account_move move
        LEFT JOIN account_edi_document edi
            ON edi.move_id = move.id AND edi.edi_format_id = %(edi_format_id)s
        WHERE move.state = 'posted'
            AND (edi.id IS NOT NULL OR COALESCE(move.l10n_sa_chain_index, 0) != 0)
            AND NOT EXISTS (
                SELECT 1 FROM l10n_sa_edi_document doc
                WHERE doc.res_model = 'account.move' AND doc.res_id = move.id
            )
        """,
        {"edi_format_id": edi_format.id if edi_format else None},
    )
    openupgrade.logged_query(
        cr,
        """
        UPDATE account_move move
        SET l10n_sa_edi_document_id = doc.id
        FROM l10n_sa_edi_document doc
        WHERE doc.res_model = 'account.move'
            AND doc.res_id = move.id
            AND move.l10n_sa_edi_document_id IS NULL
        """,
    )
    openupgrade.logged_query(
        cr,
        """
        INSERT INTO l10n_sa_edi_log (
            l10n_sa_edi_document_id, state, attachment_name, is_test, message,
            create_uid, create_date, write_uid, write_date
        )
        SELECT doc.id, doc.state, att.name,
            COALESCE(company.l10n_sa_api_mode, '') != 'prod', doc.message,
            doc.create_uid, doc.create_date, doc.write_uid, doc.write_date
        FROM l10n_sa_edi_document doc
        JOIN res_company company ON company.id = doc.company_id
        LEFT JOIN ir_attachment att ON att.id = doc.attachment_id
        WHERE doc.res_model = 'account.move'
            AND NOT EXISTS (
                SELECT 1 FROM l10n_sa_edi_log log
                WHERE log.l10n_sa_edi_document_id = doc.id
            )
        """,
    )
    openupgrade.logged_query(
        cr,
        """
        UPDATE account_move move
        SET l10n_sa_is_test = COALESCE(company.l10n_sa_api_mode, '') != 'prod'
        FROM l10n_sa_edi_document doc, res_company company
        WHERE doc.id = move.l10n_sa_edi_document_id
            AND company.id = move.company_id
        """,
    )


@openupgrade.migrate()
def migrate(env, version):
    zatca_documents(env)
