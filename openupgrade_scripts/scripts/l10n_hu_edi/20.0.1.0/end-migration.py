# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade
from psycopg2 import sql

_old_xmlid = "l10n_hu_edi.cash_rounding_1_huf"


def cash_rounding(env):
    """
    v19 shipped one rounding method for all companies, v20 creates one per
    root company from the chart template
    (account.<root company id>_cash_rounding_1_huf; l10n_hu reloads the chart
    in its own end-migration). Point the records of a company and its branches
    to that method before Odoo deletes the old one. If a record has no new
    method for its company, keep the old method.
    """
    cr = env.cr
    old = env.ref(_old_xmlid, raise_if_not_found=False)
    if not old:
        return
    cr.execute(
        """
        SELECT imf.model, imf.name
        FROM ir_model_fields imf
        WHERE imf.relation = 'account.cash.rounding'
            AND imf.ttype = 'many2one'
            AND imf.store
        """
    )
    kept = []
    for model_name, field_name in cr.fetchall():
        model = env.get(model_name)
        if (
            model is None
            or model._abstract
            or not model._auto
            or field_name not in model._fields
            or model._fields[field_name].company_dependent
        ):
            continue
        cr.execute(
            """
            SELECT 1
            FROM information_schema.columns col
            JOIN information_schema.tables tab
                ON tab.table_name = col.table_name
                AND tab.table_schema = col.table_schema
            WHERE col.table_schema = current_schema()
                AND col.table_name = %s
                AND col.column_name = %s
                AND col.data_type = 'integer'
                AND tab.table_type = 'BASE TABLE'
            """,
            (model._table, field_name),
        )
        if not cr.fetchone():
            # SQL views (no base table) and jsonb columns are not updated
            continue
        table = sql.Identifier(model._table)
        column = sql.Identifier(field_name)
        if "company_id" in model._fields and model._fields["company_id"].store:
            openupgrade.logged_query(
                cr,
                sql.SQL(
                    """
                    UPDATE {table} rec
                    SET {column} = imd.res_id
                    FROM res_company company, ir_model_data imd
                    WHERE rec.{column} = %(old)s
                        AND company.id = rec.company_id
                        AND imd.module = 'account'
                        AND imd.model = 'account.cash.rounding'
                        AND imd.name = split_part(company.parent_path, '/', 1)
                            || '_cash_rounding_1_huf'
                    """
                ).format(table=table, column=column),
                {"old": old.id},
            )
        cr.execute(
            sql.SQL("SELECT 1 FROM {table} WHERE {column} = %s LIMIT 1").format(
                table=table, column=column
            ),
            (old.id,),
        )
        if cr.fetchone():
            kept.append(f"{model_name}.{field_name}")
    if kept:
        # still in use without a replacement: drop the xmlid so the record stays
        openupgrade.logger.warning(
            "Keeping the rounding method %s, still used by %s", _old_xmlid, kept
        )
        openupgrade.logged_query(
            cr,
            """
            DELETE FROM ir_model_data
            WHERE module = 'l10n_hu_edi' AND name = 'cash_rounding_1_huf'
            """,
        )
    env.invalidate_all()


@openupgrade.migrate()
def migrate(env, version):
    cash_rounding(env)
