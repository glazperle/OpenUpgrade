# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade


def company_register_number(env):
    """
    v19 printed res.company.company_registry in the footer of the DIN 5008 documents.
    v20 reads the identifier DE_HRB of the company's contact there, the migration of
    base stored the value as OTHER: without this step the line is missing on every
    invoice
    """
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE res_partner p
        SET additional_identifiers = p.additional_identifiers
            || jsonb_build_object('DE_HRB', trim(p.additional_identifiers->>'OTHER'))
        FROM res_company c
        JOIN res_country country ON country.code = 'DE'
        WHERE c.partner_id = p.id
            AND (
                p.country_id = country.id
                OR c.account_fiscal_country_id = country.id
            )
            AND COALESCE(trim(p.additional_identifiers->>'OTHER'), '') != ''
            AND NOT p.additional_identifiers ? 'DE_HRB'
        """,
    )


@openupgrade.migrate()
def migrate(env, version):
    company_register_number(env)
