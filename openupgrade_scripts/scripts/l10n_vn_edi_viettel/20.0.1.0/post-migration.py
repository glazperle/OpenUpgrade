# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade


def res_partner_default_symbol(env):
    """
    v19 had a default symbol per customer (company dependent), v20 one per
    journal and per company. A company default would also apply to customers
    without a default in v19, so the customers and their former default are
    only logged.
    """
    cr = env.cr
    if not openupgrade.column_exists(cr, "res_partner", "l10n_vn_edi_symbol"):
        return
    # the symbol of the company with the name and template of the v19 default
    # (pre-migration copies a symbol for each company using it)
    cr.execute(
        """
        SELECT company.id, target.id, array_agg(DISTINCT partner.id ORDER BY partner.id)
        FROM res_partner partner
        CROSS JOIN LATERAL jsonb_each_text(partner.l10n_vn_edi_symbol) AS value
        JOIN res_company company ON company.id::varchar = value.key
        JOIN l10n_vn_edi_viettel_sinvoice_symbol original
            ON original.id::varchar = value.value
        JOIN l10n_vn_edi_viettel_sinvoice_symbol target
            ON target.name = original.name
            AND target.invoice_template_code = original.invoice_template_code
            AND target.company_id = company.id
        WHERE jsonb_typeof(partner.l10n_vn_edi_symbol) = 'object'
        GROUP BY company.id, target.id
        ORDER BY company.id, target.id
        """
    )
    for company_id, symbol_id, partner_ids in cr.fetchall():
        openupgrade.logger.warning(
            "Company %s: customers %s had the default SInvoice symbol %s; "
            "v20 has no default per customer, set it on a journal or the company",
            company_id,
            partner_ids,
            symbol_id,
        )


@openupgrade.migrate()
def migrate(env, version):
    res_partner_default_symbol(env)
