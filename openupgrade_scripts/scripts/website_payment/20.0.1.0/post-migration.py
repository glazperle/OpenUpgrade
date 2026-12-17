# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import logging

from openupgradelib import openupgrade

_logger = logging.getLogger(__name__)


def donation_snippets(env):
    """
    v20 replaces the donation snippet of website_payment (form posted to
    /donation/pay, route gone in v20) by the one of website_sale, built
    differently. Pages that still contain the v19 snippet are logged, the
    snippet has to be replaced there.
    """
    env.cr.execute(
        """
        SELECT v.id, v.key FROM ir_ui_view v
        WHERE (
                v.arch_db::text LIKE '%%data-snippet=\\\\"s_donation\\\\"%%'
                OR v.arch_db::text LIKE '%%/donation/pay%%'
            )
            AND (
                v.website_id IS NOT NULL
                OR NOT EXISTS (
                    SELECT 1 FROM ir_model_data imd
                    WHERE imd.model = 'ir.ui.view' AND imd.res_id = v.id
                        AND imd.module NOT IN ('__export__', '__import__')
                )
            )
        """
    )
    for view_id, key in env.cr.fetchall():
        _logger.warning(
            "View %s (%s) contains the v19 donation snippet, replace it", view_id, key
        )


@openupgrade.migrate()
def migrate(env, version):
    donation_snippets(env)
    # noupdate template of the v19 donation email, the donation snippet is
    # website_sale's in v20
    openupgrade.delete_records_safely_by_xml_id(
        env, ["website_payment.donation_mail_body"]
    )
