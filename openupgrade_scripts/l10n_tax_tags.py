# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""
Keep tax tags that a v20 tax report still uses when the localization drops
v19 report expressions.

At the end of the update Odoo unlinks the obsolete expressions. Their ondelete
hook (account.report.expression._unlink_archive_used_tags) keeps a tag only if
another expression has the tag name as formula. A formula with a sign ('-W4')
does not count, so the hook removes the tag from the taxes and archives or
deletes it although a v20 report line still reads it.
"""

from openupgradelib import openupgrade


def keep_shared_tax_tags(env, module):
    """
    Run in the post-migration of ``module``, after its data is loaded: delete
    the obsolete tax_tags expressions of the module in SQL when every tag they
    match is still the formula (with or without sign) of a loaded expression
    of the same country. The ondelete hook then has nothing to clean up for
    them; obsolete expressions with other tags are left to Odoo.
    """
    cr = env.cr
    loaded = env.registry.loaded_xmlids
    cr.execute(
        """
        SELECT imd.id, imd.name, expr.id, ltrim(expr.formula, '-'), report.country_id
        FROM ir_model_data imd
        JOIN account_report_expression expr ON expr.id = imd.res_id
        JOIN account_report_line line ON line.id = expr.report_line_id
        JOIN account_report report ON report.id = line.report_id
        WHERE imd.module = %s
            AND imd.model = 'account.report.expression'
            AND expr.engine = 'tax_tags'
        """,
        (module,),
    )
    obsolete = [row for row in cr.fetchall() if f"{module}.{row[1]}" not in loaded]
    if not obsolete:
        return
    obsolete_ids = [row[2] for row in obsolete]
    to_delete = []
    for imd_id, _name, expr_id, tag_name, country_id in obsolete:
        cr.execute(
            """
            SELECT 1
            FROM account_report_expression expr
            JOIN account_report_line line ON line.id = expr.report_line_id
            JOIN account_report report ON report.id = line.report_id
            WHERE expr.engine = 'tax_tags'
                AND ltrim(expr.formula, '-') = %s
                AND report.country_id IS NOT DISTINCT FROM %s
                AND expr.id NOT IN %s
            LIMIT 1
            """,
            (tag_name, country_id, tuple(obsolete_ids)),
        )
        if cr.fetchone():
            to_delete.append((imd_id, expr_id))
    if not to_delete:
        return
    openupgrade.logged_query(
        cr,
        "DELETE FROM account_report_expression WHERE id IN %s",
        (tuple(expr_id for _imd_id, expr_id in to_delete),),
    )
    openupgrade.logged_query(
        cr,
        "DELETE FROM ir_model_data WHERE id IN %s",
        (tuple(imd_id for imd_id, _expr_id in to_delete),),
    )
    env.invalidate_all()
