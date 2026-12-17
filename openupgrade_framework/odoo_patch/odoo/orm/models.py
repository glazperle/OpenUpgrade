# Copyright Odoo Community Association (OCA)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
import logging

from psycopg2 import sql

from odoo.models import BaseModel

from odoo.addons.base.models.ir_model import MODULE_UNINSTALL_FLAG

_logger = logging.getLogger(__name__)

# context key of ir.model.data#_process_end_unlink_record: (model, ids) of the
# obsolete record it deletes
OBSOLETE_RECORD = "openupgrade_obsolete_record"


def _foreign_keys(cr, table):
    """The single column foreign keys pointing to the id of a table: referencing
    table and column, ON DELETE action, whether the column is NOT NULL and whether
    the referencing table has an id column"""
    cr.execute(
        """
        SELECT src.relname, att.attname, con.confdeltype, att.attnotnull,
            EXISTS(
                SELECT 1 FROM pg_attribute
                WHERE attrelid = con.conrelid AND attname = 'id'
                    AND NOT attisdropped
            )
        FROM pg_constraint con
        JOIN pg_class src ON src.oid = con.conrelid
        JOIN pg_attribute att
            ON att.attrelid = con.conrelid AND att.attnum = con.conkey[1]
        JOIN pg_attribute ref
            ON ref.attrelid = con.confrelid AND ref.attnum = con.confkey[1]
        WHERE con.contype = 'f' AND con.confrelid = to_regclass(quote_ident(%s))
            AND cardinality(con.conkey) = 1 AND ref.attname = 'id'
        ORDER BY src.relname, att.attname
        """,
        (table,),
    )
    return cr.fetchall()


def _blocking_reference(cr, table, ids):
    """
    Why the database would refuse to delete the rows with these ids: a row of other
    data points to one of them with ON DELETE RESTRICT or NO ACTION, or with SET NULL
    on a NOT NULL column. Follows ON DELETE CASCADE: rows the deletion removes as well
    don't count, rows pointing to them do. Returns 'table.column' of the first such
    reference (with the cascade it is reached through), or None
    """
    foreign_keys = {}

    def may_block(table):
        """Whether a foreign key pointing to the table can refuse or pass on a
        deletion; tables without (e.g. tracking values) are not walked"""
        if table not in foreign_keys:
            foreign_keys[table] = _foreign_keys(cr, table)
        return any(
            action in ("r", "a", "c") or (action == "n" and notnull)
            for _src, _column, action, notnull, _has_id in foreign_keys[table]
        )

    deleted = {}
    through = {table: None}
    todo = [(table, set(ids))]
    while todo:
        current, current_ids = todo.pop()
        current_ids -= deleted.get(current, set())
        if not current_ids:
            continue
        deleted.setdefault(current, set()).update(current_ids)
        may_block(current)
        for src, column, action, _notnull, has_id in foreign_keys[current]:
            # rows without an id (many2many relations) can't be pointed to
            if action != "c" or not has_id or not may_block(src):
                continue
            cr.execute(
                sql.SQL("SELECT id FROM {} WHERE {} = ANY(%s)").format(
                    sql.Identifier(src), sql.Identifier(column)
                ),
                (list(current_ids),),
            )
            child_ids = {row[0] for row in cr.fetchall()}
            if child_ids:
                through.setdefault(src, f"{src}.{column}")
                todo.append((src, child_ids))
    for current, current_ids in deleted.items():
        for src, column, action, notnull, has_id in foreign_keys[current]:
            if not (action in ("r", "a") or (action == "n" and notnull)):
                continue
            params = [list(current_ids)]
            # rows the deletion removes as well don't count
            other_rows = sql.SQL("")
            if has_id:
                other_rows = sql.SQL(" AND NOT id = ANY(%s::int[])")
                params.append(list(deleted.get(src, ())))
            cr.execute(
                sql.SQL("SELECT 1 FROM {} WHERE {} = ANY(%s){} LIMIT 1").format(
                    sql.Identifier(src), sql.Identifier(column), other_rows
                ),
                params,
            )
            if cr.fetchone():
                if through[current]:
                    return f"{src}.{column} (through {through[current]})"
                return f"{src}.{column}"
    return None


def unlink(self):
    """Don't break on unlink of obsolete records
    when called from ir.model::_process_end()

    The obsolete record itself is kept without sending a DELETE that the database
    would refuse when other data still points to it. The check runs after the
    unlink overrides (which may clear such references, e.g. ir.ui.menu detaches
    its children), but before the ondelete methods: a record whose ondelete
    method would remove the references stays as well.

    This only adapts the base unlink method. If overrides of this method
    on individual models give problems, add patches for those as well.
    """
    if not self.env.context.get(MODULE_UNINSTALL_FLAG):
        return BaseModel.unlink._original_method(self)
    try:
        # the savepoint flushes first: the overrides may have changed references
        # in the cache only
        with self.env.cr.savepoint():
            used_by = self.env.context.get(OBSOLETE_RECORD) == (
                self._name,
                tuple(self.ids),
            ) and _blocking_reference(self.env.cr, self._table, self.ids)
            if used_by:
                _logger.warning(
                    "Keeping obsolete record with ids %s of model %s, it is used by %s",
                    self.ids,
                    self._name,
                    used_by,
                )
                return False
            return BaseModel.unlink._original_method(self)
    except Exception as e:
        _logger.warning(
            "Could not delete obsolete record with ids %s of model %s",
            self.ids,
            self._name,
            exc_info=e,
        )
    return False


unlink._original_method = BaseModel.unlink
BaseModel.unlink = unlink
