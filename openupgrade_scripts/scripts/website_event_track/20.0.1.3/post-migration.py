# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade
from psycopg2 import sql


def published_date(env):
    """
    published_date is new (website.published.mixin): published records get
    their creation date, the best date v19 kept. Unpublished ones stay empty,
    v20 stamps them when they get published.
    """
    for table in ("event_track",):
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
    openupgrade.load_data(env, "website_event_track", "20.0.1.3/noupdate_changes.xml")
    openupgrade.delete_record_translations(
        env.cr,
        "website_event_track",
        ["mail_template_data_track_reminder"],
        ["body_html"],
    )
    published_date(env)
