# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade

# pylint: disable=odoo-addons-relative-import
from odoo.addons.l10n_ph.models.res_partner import split_name


def res_company_rdo(env):
    """The RDO (Revenue District Office) moved from the partner to the company"""
    if not openupgrade.column_exists(env.cr, "res_partner", "l10n_ph_rdo"):
        return
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE res_company company
        SET l10n_ph_rdo = partner.l10n_ph_rdo
        FROM res_partner partner
        WHERE partner.id = company.partner_id
            AND NULLIF(TRIM(partner.l10n_ph_rdo), '') IS NOT NULL
            AND NULLIF(TRIM(company.l10n_ph_rdo), '') IS NULL
        """,
    )


def res_company_vat_registered(env):
    """
    v20 prints 'NON VAT REG' on the BIR documents of companies without the new
    flag. The v19 chart only had VAT taxes, the flag follows the sales: a
    Philippine company is VAT registered if it or one of its branches posted
    customer invoices with a VATable tax, or, without posted customer
    invoices, if its default sales tax is VATable. A main company and its
    branches share one TIN and get the same flag.
    """
    openupgrade.logged_query(
        env.cr,
        """
        WITH company_root AS (
            SELECT id, COALESCE(
                NULLIF(split_part(parent_path, '/', 1), '')::int, id
            ) AS root_id
            FROM res_company
        ),
        vatable AS (
            SELECT company.id AS company_id, tax.id AS tax_id
            FROM res_company company
            JOIN ir_model_data imd
                ON imd.module = 'account'
                AND imd.model = 'account.tax.group'
                AND imd.name = company.id::varchar || '_l10n_ph_tax_group_vatable'
            JOIN account_tax tax
                ON tax.tax_group_id = imd.res_id AND tax.amount > 0
        ),
        sales AS (
            SELECT company_root.root_id,
                bool_or(vatable.tax_id IS NOT NULL) AS with_vat
            FROM account_move move
            JOIN company_root ON company_root.id = move.company_id
            JOIN account_move_line line ON line.move_id = move.id
            LEFT JOIN vatable
                ON vatable.company_id = company_root.root_id
                AND vatable.tax_id = line.tax_line_id
            WHERE move.state = 'posted'
                AND move.move_type IN ('out_invoice', 'out_refund')
            GROUP BY company_root.root_id
        )
        UPDATE res_company company
        SET l10n_ph_is_vat_registered = TRUE
        FROM company_root, res_company root, res_country country
        WHERE company_root.id = company.id
            AND root.id = company_root.root_id
            AND country.id = company.account_fiscal_country_id
            AND country.code = 'PH'
            AND NOT COALESCE(company.l10n_ph_is_vat_registered, FALSE)
            AND COALESCE(
                (SELECT sales.with_vat FROM sales
                 WHERE sales.root_id = company_root.root_id),
                EXISTS (
                    SELECT 1 FROM vatable
                    WHERE vatable.company_id = root.id
                        AND vatable.tax_id = root.account_sale_tax_id
                )
            )
        """,
    )


def res_partner_name_parts(env):
    """
    v19 stored the first, middle and last name of a person; v20 derives them
    from the partner name and no longer stores them. Where the stored parts
    differ from that split, keep them in a note on the partner.
    """
    cr = env.cr
    if not openupgrade.column_exists(cr, "res_partner", "first_name"):
        return
    cr.execute(
        """
        SELECT id, name, COALESCE(TRIM(first_name), ''),
            COALESCE(TRIM(middle_name), ''), COALESCE(TRIM(last_name), '')
        FROM res_partner
        WHERE NULLIF(TRIM(first_name), '') IS NOT NULL
            OR NULLIF(TRIM(middle_name), '') IS NOT NULL
            OR NULLIF(TRIM(last_name), '') IS NOT NULL
        ORDER BY id
        """
    )
    differing = []
    for partner_id, name, first, middle, last in cr.fetchall():
        split_first, split_middle, split_last, suffix = split_name(name or "")
        if suffix:
            split_first += f" {suffix.replace('.', '')}"
        if (first, middle, last) == (split_first, split_middle, split_last):
            continue
        differing.append(partner_id)
        env["res.partner"].browse(partner_id).message_post(
            body=env._(
                "Name parts of the previous version (the new version derives them "
                "from the name): first name %(first)s, middle name %(middle)s, "
                "last name %(last)s",
                first=first or "-",
                middle=middle or "-",
                last=last or "-",
            ),
            subtype_xmlid="mail.mt_note",
        )
    if differing:
        openupgrade.logger.warning(
            "Partners %s had first/middle/last names that differ from the split "
            "of their name; v20 derives them from the name, the old values are "
            "in a note on the partner",
            differing,
        )


@openupgrade.migrate()
def migrate(env, version):
    res_company_rdo(env)
    res_company_vat_registered(env)
    res_partner_name_parts(env)
