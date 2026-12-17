# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade
from psycopg2 import sql

# the partner of anonymous sales moved from l10n_my_edi_pos to l10n_my_edi
_renamed_xmlids = [
    ("l10n_my_edi_pos.general_public", "l10n_my_edi.general_public"),
]


def myinvois_document_journal_and_type(env):
    """
    v20 requires the journal and the type of a MyInvois document (they drive
    its sequence). Take them from its first invoice; documents of PoS orders
    get the journal of their PoS like the v20 consolidation, the rest the
    first sales journal of the company. Documents with several invoices or
    with PoS orders are consolidated invoices.
    """
    cr = env.cr
    if not openupgrade.table_exists(cr, "myinvois_document"):
        return
    for column, sql_type in (
        ("journal_id", "integer"),
        ("move_type", "varchar"),
        ("is_consolidated_invoice", "boolean"),
        ("is_debit_note", "boolean"),
    ):
        if not openupgrade.column_exists(cr, "myinvois_document", column):
            openupgrade.logged_query(
                cr,
                sql.SQL("ALTER TABLE myinvois_document ADD COLUMN {} {}").format(
                    sql.Identifier(column), sql.SQL(sql_type)
                ),
            )
    debit_origin = sql.SQL(
        "move.debit_origin_id IS NOT NULL"
        if openupgrade.column_exists(cr, "account_move", "debit_origin_id")
        else "FALSE"
    )
    openupgrade.logged_query(
        cr,
        sql.SQL(
            """
        UPDATE myinvois_document doc
        SET journal_id = first_invoice.journal_id,
            move_type = CASE
                WHEN first_invoice.move_type IN (
                    'out_invoice', 'out_refund', 'in_invoice', 'in_refund'
                ) THEN first_invoice.move_type ELSE 'out_invoice' END,
            is_debit_note = first_invoice.is_debit_note,
            is_consolidated_invoice = first_invoice.invoice_count > 1
        FROM (
            SELECT DISTINCT ON (rel.document_id)
                rel.document_id, move.journal_id, move.move_type,
                {debit_origin} AS is_debit_note,
                count(*) OVER (PARTITION BY rel.document_id) AS invoice_count
            FROM myinvois_document_invoice_rel rel
            JOIN account_move move ON move.id = rel.invoice_id
            ORDER BY rel.document_id, move.id
        ) first_invoice
        WHERE first_invoice.document_id = doc.id AND doc.journal_id IS NULL
        """
        ).format(debit_origin=debit_origin),
    )
    if openupgrade.column_exists(cr, "myinvois_document", "pos_config_id"):
        openupgrade.logged_query(
            cr,
            """
            UPDATE myinvois_document doc
            SET journal_id = config.journal_id,
                move_type = 'out_invoice',
                is_consolidated_invoice = TRUE
            FROM pos_config config
            WHERE config.id = doc.pos_config_id
                AND config.journal_id IS NOT NULL
                AND doc.journal_id IS NULL
            """,
        )
    openupgrade.logged_query(
        cr,
        """
        UPDATE myinvois_document doc
        SET journal_id = (
                SELECT journal.id FROM account_journal journal
                WHERE journal.company_id = doc.company_id AND journal.type = 'sale'
                ORDER BY journal.sequence, journal.id LIMIT 1
            ),
            move_type = 'out_invoice'
        WHERE doc.journal_id IS NULL
        """,
    )
    openupgrade.logged_query(
        cr,
        """
        UPDATE myinvois_document
        SET is_consolidated_invoice = COALESCE(is_consolidated_invoice, FALSE),
            is_debit_note = COALESCE(is_debit_note, FALSE)
        WHERE is_consolidated_invoice IS NULL OR is_debit_note IS NULL
        """,
    )
    cr.execute("SELECT count(*) FROM myinvois_document WHERE journal_id IS NULL")
    missing = cr.fetchone()[0]
    if missing:
        openupgrade.logger.warning(
            "%s MyInvois documents have no journal (company without sales journal)",
            missing,
        )


@openupgrade.migrate()
def migrate(env, version):
    openupgrade.rename_xmlids(env.cr, _renamed_xmlids)
    myinvois_document_journal_and_type(env)
