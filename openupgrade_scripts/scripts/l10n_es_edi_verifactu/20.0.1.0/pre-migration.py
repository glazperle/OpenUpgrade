# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade


@openupgrade.migrate()
def migrate(env, version):
    # v20 records who issues the document (obligado, required). v19 only issued
    # documents in the name of the company
    openupgrade.add_columns(
        env,
        [
            (
                "l10n_es_edi_verifactu.document",
                "obligado_partner_id",
                "many2one",
                None,
                "l10n_es_edi_verifactu_document",
            )
        ],
    )
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE l10n_es_edi_verifactu_document doc
        SET obligado_partner_id = company.partner_id
        FROM res_company company
        WHERE company.id = doc.company_id
            AND doc.obligado_partner_id IS NULL
        """,
    )
