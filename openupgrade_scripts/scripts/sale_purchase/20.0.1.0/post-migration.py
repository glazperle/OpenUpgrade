# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import logging

from openupgradelib import openupgrade

_logger = logging.getLogger(__name__)


def product_template_service_tracking(env):
    """
    The company dependent v19 flag service_to_purchase is the service tracking
    'subcontract' in v20, which is not company dependent. A service flagged
    for any company that can use it (shared products: all companies, else the
    product's company and its branches) is subcontracted; a company without a
    value of its own reads the default of the field, like v19. Like the v20
    computes, a subcontracted service becomes purchasable. Left as they are and
    logged: services with another tracking or with a re-invoicing policy (v20
    allows one tracking and resets 'subcontract' when the costs are
    re-invoiced) and services without vendor (v20 refuses every write on
    them). Services subcontracted for some companies only are logged too.
    """
    cr = env.cr
    if not openupgrade.column_exists(cr, "product_template", "service_to_purchase"):
        return
    # sale renamed expense_policy to reinvoice_policy before
    cr.execute(
        """
        WITH field_default AS (
            SELECT d.company_id, d.json_value = 'true' AS value
            FROM ir_default d
            JOIN ir_model_fields f ON f.id = d.field_id
            WHERE f.model = 'product.template' AND f.name = 'service_to_purchase'
            AND d.user_id IS NULL AND d.condition IS NULL
        ), company_default AS (
            SELECT rc.id, rc.parent_path, COALESCE(
                (SELECT bool_or(value) FROM field_default WHERE company_id = rc.id),
                (SELECT bool_or(value) FROM field_default WHERE company_id IS NULL),
                FALSE
            ) AS value
            FROM res_company rc
        ), template_flag AS (
            SELECT pt.id,
                CASE
                    WHEN (pt.service_to_purchase -> cd.id::text) IS NOT NULL
                    THEN (pt.service_to_purchase -> cd.id::text) = 'true'::jsonb
                    ELSE cd.value
                END AS flag
            FROM product_template pt
            LEFT JOIN res_company pc ON pc.id = pt.company_id
            JOIN company_default cd
                ON pt.company_id IS NULL OR cd.parent_path LIKE pc.parent_path || '%'
            WHERE pt.type = 'service'
        )
        SELECT pt.id,
            COALESCE(pt.service_tracking, 'no') = 'no'
                AND COALESCE(pt.reinvoice_policy, 'no') = 'no',
            EXISTS (
                SELECT 1 FROM product_supplierinfo psi
                WHERE psi.product_tmpl_id = pt.id
            ),
            bool_and(tf.flag)
        FROM template_flag tf
        JOIN product_template pt ON pt.id = tf.id
        GROUP BY pt.id
        HAVING bool_or(tf.flag)
        """
    )
    rows = cr.fetchall()
    subcontract = [row[0] for row in rows if row[1] and row[2]]
    kept = [row[0] for row in rows if not row[1]]
    no_vendor = [row[0] for row in rows if row[1] and not row[2]]
    mixed = [row[0] for row in rows if row[1] and row[2] and not row[3]]
    if subcontract:
        openupgrade.logged_query(
            cr,
            """
            UPDATE product_template
            SET service_tracking = 'subcontract', purchase_ok = TRUE
            WHERE id IN %s
            """,
            (tuple(subcontract),),
        )
    if kept:
        _logger.warning(
            "product.template with service_to_purchase not subcontracted, they keep "
            "their service tracking or re-invoice their costs: %s",
            kept,
        )
    if no_vendor:
        _logger.warning(
            "product.template with service_to_purchase not subcontracted, they have "
            "no vendor: %s",
            no_vendor,
        )
    if mixed:
        _logger.warning(
            "product.template subcontracted for some companies only in v19, now "
            "subcontracted for all companies: %s",
            mixed,
        )


@openupgrade.migrate()
def migrate(env, version):
    product_template_service_tracking(env)
