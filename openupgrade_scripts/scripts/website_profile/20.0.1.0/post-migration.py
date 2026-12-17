# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade
from psycopg2 import sql


def published_date(env):
    """
    published_date is new (website.published.mixin): published records get
    their creation date, the best date v19 kept. Unpublished ones stay empty,
    v20 stamps them when they get published.
    """
    for table in ("gamification_badge",):
        openupgrade.logged_query(
            env.cr,
            sql.SQL(
                """
                UPDATE {} SET published_date = create_date
                WHERE is_published AND published_date IS NULL
                """
            ).format(sql.Identifier(table)),
        )


@openupgrade.migrate()
def migrate(env, version):
    openupgrade.load_data(env, "website_profile", "20.0.1.0/noupdate_changes.xml")
    openupgrade.delete_record_translations(
        env.cr, "website_profile", ["validation_email"], ["body_html"]
    )
    published_date(env)
