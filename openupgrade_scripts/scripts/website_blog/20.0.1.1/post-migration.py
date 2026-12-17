# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade
from psycopg2 import sql

_V19_DEFAULT_COVER = (
    '{"background-image": "url(\'/website_blog/static/src/img/cover_5.jpg\')", '
    '"resize_class": "o_record_has_cover o_half_screen_height", "opacity": "0.4"}'
)
_V20_DEFAULT_COVER = (
    '{"background-image": "url(\'/website_blog/static/src/img/cover_6.webp\')", '
    '"resize_class": "o_record_has_cover o_half_screen_height", "opacity": "0.4", '
    '"background_color_class": "o_cc5"}'
)
# images of the module that v20 ships as webp instead of jpg/jpeg
_IMAGE = (
    r"(/website_blog/static/src/img/(blog_[12]|content_[1-7]_1|cover_[1-7]))\.jpe?g"
)


def blog_cover_images(env):
    """
    v20 ships the images of the module as webp, the jpg/jpeg files of v19 are
    gone. The cover of the default blog, if still the one of the v19 data,
    gets the v20 default (noupdate_changes.xml leaves it out, so that a cover
    the user chose stays). Covers and contents pointing to the v19 files get
    the webp file of the same name.
    """
    cr = env.cr
    blog = env.ref("website_blog.blog_blog_1", raise_if_not_found=False)
    if blog:
        openupgrade.logged_query(
            cr,
            "UPDATE blog_blog SET cover_properties = %s"
            " WHERE id = %s AND cover_properties = %s",
            (_V20_DEFAULT_COVER, blog.id, _V19_DEFAULT_COVER),
        )
    for table in ("blog_blog", "blog_post"):
        openupgrade.logged_query(
            cr,
            sql.SQL(
                """
                UPDATE {}
                SET cover_properties = regexp_replace(
                    cover_properties, %(image)s, '\\1.webp', 'g')
                WHERE cover_properties ~ %(image)s
                """
            ).format(sql.Identifier(table)),
            {"image": _IMAGE},
        )
    openupgrade.logged_query(
        cr,
        """
        UPDATE blog_post
        SET content = regexp_replace(content::text, %(image)s, '\\1.webp', 'g')::jsonb
        WHERE content::text ~ %(image)s
        """,
        {"image": _IMAGE},
    )


def blog_post_published_date(env):
    """
    v19 showed post_date as date of a post: its published_date, else its
    creation date. v20 shows published_date: published posts get post_date.

    A post published with a future date was scheduled in v19 (hidden until
    that date). v20 schedules with publish_on on unpublished posts: such posts
    are unpublished and scheduled. They keep published_date, so the cron that
    publishes them does not announce them a second time.
    """
    cr = env.cr
    if openupgrade.column_exists(cr, "blog_post", "post_date"):
        openupgrade.logged_query(
            cr,
            """
            UPDATE blog_post SET published_date = post_date
            WHERE is_published AND published_date IS NULL
            """,
        )
    openupgrade.logged_query(
        cr,
        """
        UPDATE blog_post SET publish_on = published_date, is_published = FALSE
        WHERE is_published AND publish_on IS NULL
            AND published_date > (NOW() AT TIME ZONE 'UTC')
        """,
    )
    if cr.rowcount:
        env["blog.post"]._manage_next_scheduled_action()


def website_designers_blog_manager(env):
    """
    v19 gave website designers full access to blogs, posts and tags; v20 gives it
    to the new group Blog Manager only, which the module data gives root and
    admin. The website designers get it, so that they keep managing the blogs.
    """
    designer = env.ref("website.group_website_designer", raise_if_not_found=False)
    manager = env.ref(
        "website_blog.group_website_blog_manager", raise_if_not_found=False
    )
    if designer and manager:
        users = designer.all_user_ids - manager.all_user_ids
        if users:
            manager.user_ids = [(4, user.id) for user in users]


@openupgrade.migrate()
def migrate(env, version):
    openupgrade.load_data(env, "website_blog", "20.0.1.1/noupdate_changes.xml")
    openupgrade.delete_record_translations(
        env.cr, "website_blog", ["blog_post_template_new_post"], ["arch_db"]
    )
    blog_post_published_date(env)
    blog_cover_images(env)
    website_designers_blog_manager(env)
