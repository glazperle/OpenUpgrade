# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade


def product_product_hs_code(env):
    """
    The HS code and the country of origin were stored on the template in v19
    and are stored on each variant in v20 (the template only shows the value
    of a single variant). Give every variant, archived ones included, the
    value of its template, unless the variant has one already (a column a
    module of v19 stored on the variant).
    """
    openupgrade.add_columns(
        env,
        [
            ("product.product", field, field_type, None, "product_product")
            for field, field_type in (
                ("hs_code", "char"),
                ("country_of_origin", "many2one"),
            )
            if not openupgrade.column_exists(env.cr, "product_product", field)
        ],
    )
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE product_product pp
        SET hs_code = COALESCE(pp.hs_code, pt.hs_code),
            country_of_origin = COALESCE(pp.country_of_origin, pt.country_of_origin)
        FROM product_template pt
        WHERE pt.id = pp.product_tmpl_id
        AND (
            pp.hs_code IS NULL AND pt.hs_code IS NOT NULL
            OR pp.country_of_origin IS NULL AND pt.country_of_origin IS NOT NULL
        )
        """,
    )


@openupgrade.migrate()
def migrate(env, version):
    product_product_hs_code(env)
