# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade


def account_tax_tds(env):
    """
    v20 builds TDS on l10n_account_withholding_tax: the v19 TDS taxes without use
    (type_tax_use 'none', tax type tds_sale/tds_purchase) become withholding
    taxes of sales or purchases with the tax type tds
    """
    cr = env.cr
    openupgrade.logged_query(
        cr,
        "ALTER TABLE account_tax ADD COLUMN IF NOT EXISTS is_withholding_tax boolean",
    )
    openupgrade.logged_query(
        cr,
        """
        UPDATE account_tax
        SET type_tax_use = CASE
                WHEN type_tax_use IN ('sale', 'purchase') THEN type_tax_use
                WHEN l10n_in_tax_type = 'tds_sale' THEN 'sale'
                ELSE 'purchase' END,
            is_withholding_tax = TRUE,
            l10n_in_tax_type = 'tds'
        WHERE l10n_in_tax_type IN ('tds_sale', 'tds_purchase')
        """,
    )


def account_move_line_gstr_section(env):
    """
    The legacy sections purchase_b2c_regular and purchase_cdnur_regular are gone;
    v19 already computed these lines as out of scope
    """
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE account_move_line
        SET l10n_in_gstr_section = 'purchase_out_of_scope'
        WHERE l10n_in_gstr_section IN ('purchase_b2c_regular', 'purchase_cdnur_regular')
        """,
    )


def res_company_gst(env):
    """
    l10n_in_is_gst_registered becomes the registration type; v19 only knew the
    regular scheme. The column is filled before v20 computes it, as the compute
    only sets branches (from their root company). The TDS account becomes the
    generic withholding tax base account.
    """
    cr = env.cr
    if openupgrade.column_exists(cr, "res_company", "l10n_in_is_gst_registered"):
        openupgrade.logged_query(
            cr,
            "ALTER TABLE res_company "
            "ADD COLUMN IF NOT EXISTS l10n_in_gst_registration_type varchar",
        )
        openupgrade.logged_query(
            cr,
            """
            UPDATE res_company
            SET l10n_in_gst_registration_type = 'regular'
            WHERE l10n_in_is_gst_registered
                AND l10n_in_gst_registration_type IS NULL
            """,
        )
        # branches follow their root company, as the v20 compute does
        openupgrade.logged_query(
            cr,
            """
            UPDATE res_company company
            SET l10n_in_gst_registration_type = root.l10n_in_gst_registration_type
            FROM res_company root
            WHERE company.parent_id IS NOT NULL
                AND root.id = split_part(company.parent_path, '/', 1)::integer
                AND company.l10n_in_gst_registration_type
                    IS DISTINCT FROM root.l10n_in_gst_registration_type
            """,
        )
    if openupgrade.column_exists(cr, "res_company", "l10n_in_withholding_account_id"):
        openupgrade.logged_query(
            cr,
            "ALTER TABLE res_company "
            "ADD COLUMN IF NOT EXISTS withholding_tax_base_account_id integer",
        )
        openupgrade.logged_query(
            cr,
            """
            UPDATE res_company
            SET withholding_tax_base_account_id = l10n_in_withholding_account_id
            WHERE withholding_tax_base_account_id IS NULL
                AND l10n_in_withholding_account_id IS NOT NULL
            """,
        )


@openupgrade.migrate()
def migrate(env, version):
    account_tax_tds(env)
    account_move_line_gstr_section(env)
    res_company_gst(env)
    # v20 drops the half-up cash rounding of l10n_in; invoices and journals
    # may use it, keep it
    openupgrade.set_xml_ids_noupdate_value(
        env, "l10n_in", ["cash_rounding_in_half_up"], True
    )
