# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade
from psycopg2 import sql

# text columns that may show the venue of an event, and the column with the model
# of the rendered record (templates on event.event use object.address_inline)
_venue_columns = {
    "mail_template": (["subject", "body_html"], "model"),
    "sms_template": (["body"], "model"),
    "mailing_mailing": (["body_html", "body_arch"], None),
}

# other places that may use the field: reported, not changed
_reported_columns = {
    "ir_ui_view": "arch_db",
    "ir_act_server": "code",
}


def _column_type(cr, table, column):
    cr.execute(
        """
        SELECT data_type FROM information_schema.columns
        WHERE table_name=%s AND column_name=%s
        """,
        (table, column),
    )
    row = cr.fetchone()
    return row and row[0]


def contact_address_inline(env):
    """
    event.event#address_inline is contact_address_inline in v20: templates and
    mailings changed or written by hand would fail to render. Only the field of the
    event is renamed, v20 partners have an address_inline too. Views and server
    actions that still use it after that are reported
    """
    cr = env.cr
    for table, (columns, model_column) in _venue_columns.items():
        patterns = [(r"(event_id\.)address_inline\M", sql.SQL("TRUE"))]
        if model_column:
            patterns.append(
                (
                    r"(object\.)address_inline\M",
                    sql.SQL("{}='event.event'").format(sql.Identifier(model_column)),
                )
            )
        for column in columns:
            column_type = _column_type(cr, table, column)
            if not column_type:
                continue
            cast = sql.SQL("::jsonb" if column_type == "jsonb" else "")
            for pattern, condition in patterns:
                openupgrade.logged_query(
                    cr,
                    sql.SQL(
                        r"""
                        UPDATE {table}
                        SET {column}=regexp_replace(
                            {column}::text, %(pattern)s, '\1contact_address_inline',
                            'g'
                        ){cast}
                        WHERE {condition} AND {column}::text ~ %(pattern)s
                        """
                    ).format(
                        table=sql.Identifier(table),
                        column=sql.Identifier(column),
                        cast=cast,
                        condition=condition,
                    ),
                    {"pattern": pattern},
                )
    reported = {table: (column,) for table, column in _reported_columns.items()}
    reported.update(
        {table: columns for table, (columns, _model) in _venue_columns.items()}
    )
    for table, columns in reported.items():
        for column in columns:
            if not _column_type(cr, table, column):
                continue
            cr.execute(
                sql.SQL(
                    r"SELECT id FROM {} WHERE {}::text ~ "
                    r"'event[a-z_]*\.address_inline\M'"
                ).format(sql.Identifier(table), sql.Identifier(column))
            )
            ids = [row[0] for row in cr.fetchall()]
            if ids:
                openupgrade.message(
                    cr,
                    "event",
                    table,
                    column,
                    "Records %s may still use address_inline of an event, which is "
                    "contact_address_inline in v20",
                    ids,
                )


@openupgrade.migrate()
def migrate(env, version):
    openupgrade.load_data(env, "event", "20.0.1.9/noupdate_changes.xml")
    contact_address_inline(env)
