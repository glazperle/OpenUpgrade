# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade

# Tax tags of the withholding reports that v20 defines as data records. v19
# created tags of the same name from the expressions of the PND3/PND53 tax
# reports, which v20 drops; the new records would violate
# account_account_tag_name_uniq.
_tags = {
    "tag_th_pnd3": "PND3",
    "tag_th_income_pnd3": "Income PND3",
    "tag_th_pnd53": "PND53",
    "tag_th_income_pnd53": "Income PND53",
}
_expressions = [
    "tax_report_total_remittance_pnd3",
    "tax_report_total_income_pnd3",
    "tax_report_total_remittance_pnd53",
    "tax_report_total_income_pnd53",
]


def adopt_existing_tags(env):
    """
    Give the existing tags the xmlids of the new data records, and drop the
    obsolete expressions that generated them: unlinking them at the end of the
    update would archive or delete the tags and remove them from the taxes
    """
    cr = env.cr
    for name, tag_name in _tags.items():
        if env.ref(f"l10n_th.{name}", raise_if_not_found=False):
            continue
        cr.execute(
            """
            SELECT tag.id
            FROM account_account_tag tag
            JOIN res_country c ON c.id = tag.country_id
            WHERE tag.name->>'en_US' = %s
                AND tag.applicability = 'taxes'
                AND c.code = 'TH'
            ORDER BY tag.active DESC, tag.id
            LIMIT 1
            """,
            (tag_name,),
        )
        row = cr.fetchone()
        if row:
            openupgrade.add_xmlid(
                cr, "l10n_th", name, "account.account.tag", row[0], noupdate=True
            )
    openupgrade.logged_query(
        cr,
        """
        DELETE FROM account_report_expression expr
        USING ir_model_data imd
        WHERE imd.module = 'l10n_th'
            AND imd.model = 'account.report.expression'
            AND imd.name IN %s
            AND expr.id = imd.res_id
        """,
        (tuple(_expressions),),
    )
    openupgrade.logged_query(
        cr,
        """
        DELETE FROM ir_model_data
        WHERE module = 'l10n_th'
            AND model = 'account.report.expression'
            AND name IN %s
        """,
        (tuple(_expressions),),
    )


@openupgrade.migrate()
def migrate(env, version):
    adopt_existing_tags(env)
