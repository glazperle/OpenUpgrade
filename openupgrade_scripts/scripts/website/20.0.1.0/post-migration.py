# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import logging

from openupgradelib import openupgrade
from psycopg2 import sql

_logger = logging.getLogger(__name__)

_SOCIAL_FIELDS = (
    "social_discord",
    "social_facebook",
    "social_github",
    "social_instagram",
    "social_linkedin",
    "social_tiktok",
    "social_twitter",
    "social_youtube",
)


def website_menu_manual_url(env):
    """
    The url of a menu is computed in v20: the url of its page, else
    manual_url. v19 stored it, so menus without page keep it as manual_url
    (external links, controller routes such as /blog or /shop).
    """
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE website_menu
        SET manual_url = url
        WHERE page_id IS NULL AND COALESCE(url, '') != ''
            AND COALESCE(manual_url, '') = ''
        """,
    )


def website_social_links(env):
    """
    The links to social networks of the websites are gone, v20 uses those of
    the company (social_media, the defaults of the website fields in v19).
    The footer of v19 showed the links of the website: they go to its company.
    If websites of one company had different links, the first website wins
    and the others are logged.
    """
    cr = env.cr
    for field in _SOCIAL_FIELDS:
        if not openupgrade.column_exists(
            cr, "website", field
        ) or not openupgrade.column_exists(cr, "res_company", field):
            continue
        cr.execute(
            sql.SQL(
                """
                SELECT company_id, {field}, id FROM website
                WHERE COALESCE({field}, '') != ''
                ORDER BY company_id, sequence, id
                """
            ).format(field=sql.Identifier(field))
        )
        first = {}
        for company_id, value, website_id in cr.fetchall():
            if company_id not in first:
                first[company_id] = value
            elif value != first[company_id]:
                _logger.warning(
                    "Website %s: %s %s replaced by %s, the link of its company",
                    website_id,
                    field,
                    value,
                    first[company_id],
                )
        for company_id, value in first.items():
            openupgrade.logged_query(
                cr,
                sql.SQL("UPDATE res_company SET {} = %s WHERE id = %s").format(
                    sql.Identifier(field)
                ),
                (value, company_id),
            )


def website_publish_dates(env):
    """
    date_publish of pages is gone: v19 showed a published page only from that
    date on, v20 publishes it at publish_on. A published page whose date is
    still ahead is scheduled (unpublished, publish_on). The records published
    in v19 get published_date (the date of the publication, v20 stamps it on
    publishing and sorts by it): date_publish for pages, else the creation
    date.
    """
    cr = env.cr
    if openupgrade.column_exists(cr, "website_page", "date_publish"):
        openupgrade.logged_query(
            cr,
            """
            UPDATE website_page
            SET publish_on = date_publish, is_published = FALSE
            WHERE is_published AND date_publish > (now() AT TIME ZONE 'UTC')
            """,
        )
        openupgrade.logged_query(
            cr,
            """
            UPDATE website_page
            SET published_date = COALESCE(date_publish, create_date)
            WHERE is_published AND published_date IS NULL
            """,
        )
    for table in (
        "res_partner",
        "website_page",
        "website_controller_page",
        "website_snippet_filter",
    ):
        openupgrade.logged_query(
            cr,
            sql.SQL(
                """
                UPDATE {table} SET published_date = create_date
                WHERE is_published AND published_date IS NULL
                """
            ).format(table=sql.Identifier(table)),
        )
    cr.execute("SELECT 1 FROM website_page WHERE publish_on IS NOT NULL LIMIT 1")
    if cr.fetchone():
        env["website.page"]._manage_next_scheduled_action()


def website_cookie_policy(env):
    """
    v20 links the cookie policy page of a website (cookie_policy_id). v19
    created it as the page /cookie-policy of the website when the cookies bar
    was enabled.
    """
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE website w
        SET cookie_policy_id = (
            SELECT min(p.id) FROM website_page p
            WHERE p.website_id = w.id AND p.url->>'en_US' = '/cookie-policy'
        )
        WHERE w.cookies_bar AND w.cookie_policy_id IS NULL
        """,
    )


@openupgrade.migrate()
def migrate(env, version):
    openupgrade.load_data(env, "website", "20.0.1.0/noupdate_changes.xml")
    website_menu_manual_url(env)
    website_social_links(env)
    website_publish_dates(env)
    website_cookie_policy(env)
