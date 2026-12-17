# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade


def forum_post_write_date_content(env):
    """
    The date of the last content change is new; the closest date v19 kept is
    the date of the last change of the post. Filled before the module is
    loaded, as writes during the update change write_date.
    """
    cr = env.cr
    if openupgrade.column_exists(cr, "forum_post", "write_date_content"):
        return
    openupgrade.logged_query(
        cr, "ALTER TABLE forum_post ADD COLUMN write_date_content timestamp"
    )
    openupgrade.logged_query(
        cr, "UPDATE forum_post SET write_date_content = write_date"
    )


@openupgrade.migrate()
def migrate(env, version):
    forum_post_write_date_content(env)
