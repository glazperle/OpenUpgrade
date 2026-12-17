# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from collections import defaultdict

from openupgradelib import openupgrade
from psycopg2 import sql

_symbol_table = "l10n_vn_edi_viettel_sinvoice_symbol"


def _symbol_companies(cr):
    """{symbol id: company ids} of the invoices and customer defaults using it"""
    users = defaultdict(set)
    cr.execute(
        """
        SELECT DISTINCT l10n_vn_edi_invoice_symbol, company_id FROM account_move
        WHERE l10n_vn_edi_invoice_symbol IS NOT NULL
        """
    )
    for symbol_id, company_id in cr.fetchall():
        users[symbol_id].add(company_id)
    if openupgrade.column_exists(cr, "res_partner", "l10n_vn_edi_symbol"):
        # company dependent: {"<company id>": <symbol id>}
        cr.execute(
            """
            SELECT DISTINCT value.value::integer, company.id
            FROM res_partner, jsonb_each_text(l10n_vn_edi_symbol) AS value
            JOIN res_company company ON company.id::varchar = value.key
            WHERE l10n_vn_edi_symbol IS NOT NULL
                AND jsonb_typeof(l10n_vn_edi_symbol) = 'object'
                AND value.value ~ '^[0-9]+$'
            """
        )
        for symbol_id, company_id in cr.fetchall():
            users[symbol_id].add(company_id)
    return users


def sinvoice_symbol(env):
    """
    v20 drops the template model: a symbol keeps its template code and belongs
    to a company. A v19 symbol goes to the companies whose invoices or customer
    defaults use it (a copy for each further company, the invoices follow),
    an unused symbol to the Vietnamese companies.
    """
    cr = env.cr
    if not openupgrade.table_exists(cr, "l10n_vn_edi_viettel_sinvoice_template"):
        return
    for column, sql_type in (
        ("invoice_template_code", "varchar"),
        ("company_id", "integer"),
        ("active", "boolean"),
    ):
        if not openupgrade.column_exists(cr, _symbol_table, column):
            openupgrade.logged_query(
                cr,
                sql.SQL("ALTER TABLE {} ADD COLUMN {} {}").format(
                    sql.Identifier(_symbol_table),
                    sql.Identifier(column),
                    sql.SQL(sql_type),
                ),
            )
    openupgrade.logged_query(
        cr,
        """
        UPDATE l10n_vn_edi_viettel_sinvoice_symbol symbol
        SET invoice_template_code = template.name
        FROM l10n_vn_edi_viettel_sinvoice_template template
        WHERE template.id = symbol.invoice_template_id
            AND symbol.invoice_template_code IS NULL
        """,
    )
    openupgrade.logged_query(
        cr,
        "UPDATE l10n_vn_edi_viettel_sinvoice_symbol SET active = TRUE "
        "WHERE active IS NULL",
    )
    cr.execute(
        """
        SELECT company.id FROM res_company company
        JOIN res_country country ON country.id = company.account_fiscal_country_id
        WHERE country.code = 'VN'
        ORDER BY company.id
        """
    )
    vn_companies = [row[0] for row in cr.fetchall()]
    if not vn_companies:
        cr.execute("SELECT min(id) FROM res_company")
        vn_companies = [cr.fetchone()[0]]
    users = _symbol_companies(cr)
    # v20 makes symbols unique per template code and company; the copies below
    # would violate the v19 constraint (name, template)
    openupgrade.logged_query(
        cr,
        "ALTER TABLE l10n_vn_edi_viettel_sinvoice_symbol DROP CONSTRAINT IF EXISTS "
        "l10n_vn_edi_viettel_sinvoice_symbol_name_template_uniq",
    )
    cr.execute(
        "SELECT id FROM l10n_vn_edi_viettel_sinvoice_symbol "
        "WHERE company_id IS NULL ORDER BY id"
    )
    for (symbol_id,) in cr.fetchall():
        companies = sorted(users.get(symbol_id) or vn_companies)
        cr.execute(
            "UPDATE l10n_vn_edi_viettel_sinvoice_symbol SET company_id = %s "
            "WHERE id = %s",
            (companies[0], symbol_id),
        )
        for company_id in companies[1:]:
            cr.execute(
                """
                INSERT INTO l10n_vn_edi_viettel_sinvoice_symbol (
                    name, invoice_template_id, invoice_template_code, company_id,
                    active, create_uid, create_date, write_uid, write_date
                )
                SELECT name, invoice_template_id, invoice_template_code, %s,
                    active, create_uid, create_date, write_uid, write_date
                FROM l10n_vn_edi_viettel_sinvoice_symbol
                WHERE id = %s
                RETURNING id
                """,
                (company_id, symbol_id),
            )
            copy_id = cr.fetchone()[0]
            openupgrade.logged_query(
                cr,
                """
                UPDATE account_move SET l10n_vn_edi_invoice_symbol = %s
                WHERE l10n_vn_edi_invoice_symbol = %s AND company_id = %s
                """,
                (copy_id, symbol_id, company_id),
            )


def account_move_invoice_state(env):
    """
    v20 drops the state 'canceled': cancelling an invoice on SInvoice is gone.
    Clear the SInvoice data of these invoices like v19 did when they were reset
    to draft, so v20 can issue a new SInvoice invoice if they are posted again.
    The files stay as attachments.
    """
    cr = env.cr
    columns = [
        "l10n_vn_edi_invoice_state",
        "l10n_vn_edi_invoice_transaction_id",
        "l10n_vn_edi_invoice_number",
        "l10n_vn_edi_reservation_code",
        "l10n_vn_edi_issue_date",
        "l10n_vn_edi_sinvoice_file_id",
        "l10n_vn_edi_sinvoice_xml_file_id",
        "l10n_vn_edi_sinvoice_pdf_file_id",
    ]
    columns = [c for c in columns if openupgrade.column_exists(cr, "account_move", c)]
    openupgrade.logged_query(
        cr,
        sql.SQL(
            "UPDATE account_move SET {} WHERE l10n_vn_edi_invoice_state = 'canceled'"
        ).format(
            sql.SQL(", ").join(
                sql.SQL("{} = NULL").format(sql.Identifier(c)) for c in columns
            )
        ),
    )


@openupgrade.migrate()
def migrate(env, version):
    sinvoice_symbol(env)
    account_move_invoice_state(env)
