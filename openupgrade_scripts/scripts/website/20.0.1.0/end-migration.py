# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import json
import logging
import re

from openupgradelib import openupgrade

_logger = logging.getLogger(__name__)
_FA_XPATH = re.compile(r"<xpath[^>]*expr=\"[^\"]*fa-[^\"]*\"")
_SOCIAL_ROUTE = re.compile(r"(href=[\"'])/website/social/(\w+)([\"'])")


def website_views_fa_xpath(env):
    """
    The module views use material icons in v20; the end-migration of base converts
    t-esc and the font awesome classes of all views. Inheriting views that locate
    elements by a font awesome class (website specific copies, pages and other
    views without module xmlid) no longer match: they are reported.
    """
    cr = env.cr
    cr.execute(
        """
        SELECT v.id, v.arch_db
        FROM ir_ui_view v
        WHERE v.type = 'qweb' AND v.inherit_id IS NOT NULL
            AND v.arch_db::text LIKE '%%fa-%%'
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
    for view_id, arch_db in cr.fetchall():
        if any(_FA_XPATH.search(arch or "") for arch in (arch_db or {}).values()):
            _logger.warning(
                "View %s locates elements by a font awesome class, check it",
                view_id,
            )


def website_social_route_links(env):
    """
    v19 linked the social networks through /website/social/<network>, which
    redirected to the link of the website; v20 has no such route. Links in views
    (pages, footers, website specific copies) point to the link of the company of
    the website now (the post-migration moved the links of the websites to their
    companies), or to # where the company has none.
    """
    cr = env.cr
    cr.execute(
        """
        SELECT v.id, v.arch_db, COALESCE(
            w.company_id, (SELECT id FROM res_company ORDER BY id LIMIT 1)
        )
        FROM ir_ui_view v
        LEFT JOIN website w ON w.id = v.website_id
        WHERE v.arch_db::text LIKE '%%/website/social/%%'
        """
    )
    rows = cr.fetchall()
    companies = {}
    for view_id, arch_db, company_id in rows:
        if company_id not in companies:
            company = env["res.company"].browse(company_id)
            companies[company_id] = company
        company = companies[company_id]

        def link(match, company=company):
            field = f"social_{match.group(2)}"
            url = company[field] if field in company._fields else False
            return f"{match.group(1)}{url or '#'}{match.group(3)}"

        new_arch = {
            lang: _SOCIAL_ROUTE.sub(link, arch or "")
            for lang, arch in (arch_db or {}).items()
        }
        if new_arch != arch_db:
            cr.execute(
                "UPDATE ir_ui_view SET arch_db = %s WHERE id = %s",
                (json.dumps(new_arch), view_id),
            )
            _logger.info("View %s: links to /website/social/ replaced", view_id)


@openupgrade.migrate()
def migrate(env, version):
    openupgrade.cow_templates_replicate_upstream(env.cr)
    website_views_fa_xpath(env)
    website_social_route_links(env)
