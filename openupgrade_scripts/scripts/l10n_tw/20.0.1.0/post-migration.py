# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade


@openupgrade.migrate()
def migrate(env, version):
    """
    v19 stripped report formulas, v20 loads them as written (' P VAT EX 73').
    The update then creates a second tag ' P VAT EX 73' that no tax carries,
    and the report line reads it instead of the tag 'P VAT EX 73' on the
    taxes. Strip the tax_tags formulas of l10n_tw again and delete the unused
    tags with the raw name. The module data keeps the raw formula: the next
    update of l10n_tw writes it back and creates the raw tag again, as in a
    new v20 database, as long as the data is not fixed in Odoo.
    """
    cr = env.cr
    cr.execute(
        """
        SELECT expr.id, expr.formula,
            regexp_replace(trim(expr.formula), '\\s+', ' ', 'g')
        FROM account_report_expression expr
        JOIN ir_model_data imd
            ON imd.model = 'account.report.expression'
            AND imd.res_id = expr.id
            AND imd.module = 'l10n_tw'
        WHERE expr.engine = 'tax_tags'
            AND expr.formula != regexp_replace(trim(expr.formula), '\\s+', ' ', 'g')
        """
    )
    for expr_id, formula, clean in cr.fetchall():
        # the raw tag is only removed when the clean one exists and nothing
        # uses the raw one
        openupgrade.logged_query(
            cr,
            """
            DELETE FROM account_account_tag tag
            USING res_country country
            WHERE country.id = tag.country_id
                AND country.code = 'TW'
                AND tag.applicability = 'taxes'
                AND tag.name->>'en_US' = %(raw)s
                AND EXISTS (
                    SELECT 1 FROM account_account_tag other
                    WHERE other.country_id = tag.country_id
                        AND other.applicability = 'taxes'
                        AND other.name->>'en_US' = %(clean)s
                )
                AND NOT EXISTS (
                    SELECT 1 FROM account_account_tag_account_tax_repartition_line_rel r
                    WHERE r.account_account_tag_id = tag.id
                )
                AND NOT EXISTS (
                    SELECT 1 FROM account_account_tag_account_move_line_rel r
                    WHERE r.account_account_tag_id = tag.id
                )
            """,
            {"raw": formula.lstrip("-"), "clean": clean.lstrip("-")},
        )
        # the raw tag is in use (or the clean one is missing): keep the
        # formula that finds it
        cr.execute(
            """
            SELECT 1 FROM account_account_tag tag
            JOIN res_country country ON country.id = tag.country_id
            WHERE country.code = 'TW'
                AND tag.applicability = 'taxes'
                AND tag.name->>'en_US' = %s
            """,
            (formula.lstrip("-"),),
        )
        if cr.fetchone():
            openupgrade.logger.warning(
                "l10n_tw: tag '%s' is in use, formula of report expression %s "
                "left as it is",
                formula.lstrip("-"),
                expr_id,
            )
            continue
        openupgrade.logged_query(
            cr,
            "UPDATE account_report_expression SET formula = %s WHERE id = %s",
            (clean, expr_id),
        )
    env.invalidate_all()
