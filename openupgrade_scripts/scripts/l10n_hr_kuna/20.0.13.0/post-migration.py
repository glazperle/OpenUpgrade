# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade


@openupgrade.migrate()
def migrate(env, version):
    """
    v19 collapsed the spaces of report formulas, v20 loads them as written
    ('-I.2.3. Tuzemne  - bez prava odbitka') and renames the existing tag to
    the raw formula. The chart template looks tags up by the collapsed name
    and reports the tag as missing, while the tax report looks it up by the
    raw formula. Collapse the spaces in the tax_tags formulas of l10n_hr_kuna
    and in the names of their tags, so both find the tag. The module data
    keeps the raw formula: the next update of l10n_hr_kuna writes it back and
    renames the tag again, as long as the data is not fixed in Odoo.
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
            AND imd.module = 'l10n_hr_kuna'
        WHERE expr.engine = 'tax_tags'
            AND expr.formula != regexp_replace(trim(expr.formula), '\\s+', ' ', 'g')
        """
    )
    for expr_id, formula, clean in cr.fetchall():
        openupgrade.logged_query(
            cr,
            """
            UPDATE account_account_tag tag
            SET name = jsonb_set(tag.name, '{en_US}', to_jsonb(%(clean)s::text))
            FROM res_country country
            WHERE country.id = tag.country_id
                AND country.code = 'HR'
                AND tag.applicability = 'taxes'
                AND tag.name->>'en_US' = %(raw)s
                AND NOT EXISTS (
                    SELECT 1 FROM account_account_tag other
                    WHERE other.country_id = tag.country_id
                        AND other.applicability = 'taxes'
                        AND other.name->>'en_US' = %(clean)s
                )
            """,
            {"raw": formula.lstrip("-"), "clean": clean.lstrip("-")},
        )
        # a tag with the collapsed name existed already: the raw tag stays on
        # the taxes, and so does the formula that finds it
        if _raw_tag_exists(cr, formula.lstrip("-")):
            openupgrade.logger.warning(
                "l10n_hr_kuna: tags '%s' and '%s' both exist, formula of report "
                "expression %s left as it is",
                formula.lstrip("-"),
                clean.lstrip("-"),
                expr_id,
            )
            continue
        openupgrade.logged_query(
            cr,
            "UPDATE account_report_expression SET formula = %s WHERE id = %s",
            (clean, expr_id),
        )
    env.invalidate_all()


def _raw_tag_exists(cr, name):
    cr.execute(
        """
        SELECT 1 FROM account_account_tag tag
        JOIN res_country country ON country.id = tag.country_id
        WHERE country.code = 'HR'
            AND tag.applicability = 'taxes'
            AND tag.name->>'en_US' = %s
        """,
        (name,),
    )
    return bool(cr.fetchone())
