# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade
from psycopg2 import sql


def published_date(env):
    """
    published_date is new (website.published.mixin): published records get
    their creation date, the best date v19 kept. Unpublished ones stay empty,
    v20 stamps them when they get published.
    """
    for table in ("slide_channel", "slide_channel_tag_group"):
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
    # noupdate_changes.xml leaves out the Google app key of base.default_website:
    # the record is the v19 website.default_website, renamed by base, and the
    # value is the one of v19; loading it would replace the key of the user.
    openupgrade.load_data(env, "website_slides", "20.0.2.7/noupdate_changes.xml")
    openupgrade.delete_record_translations(
        env.cr,
        "website_slides",
        ["mail_template_slide_channel_enroll", "mail_template_slide_channel_invite"],
        ["body_html"],
    )
    published_date(env)
