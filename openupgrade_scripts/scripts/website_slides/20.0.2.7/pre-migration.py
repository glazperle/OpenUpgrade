# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade

_renamed_fields = [
    ("slide.slide", "slide_slide", "date_published", "published_date"),
]


def slide_channel_partner_completion_date(env):
    """
    completion_date is a new stored compute: the ORM would stamp the date of
    the migration on every completed course. Completed courses get the date
    their last content was completed, else the date of the last change of the
    enrollment.
    """
    cr = env.cr
    if openupgrade.column_exists(cr, "slide_channel_partner", "completion_date"):
        return
    openupgrade.logged_query(
        cr, "ALTER TABLE slide_channel_partner ADD COLUMN completion_date timestamp"
    )
    openupgrade.logged_query(
        cr,
        """
        UPDATE slide_channel_partner scp
        SET completion_date = COALESCE(
            (
                SELECT MAX(ssp.write_date)
                FROM slide_slide_partner ssp
                WHERE ssp.channel_id = scp.channel_id
                    AND ssp.partner_id = scp.partner_id
                    AND ssp.completed
            ),
            scp.write_date
        )
        WHERE scp.member_status = 'completed'
        """,
    )


@openupgrade.migrate()
def migrate(env, version):
    if openupgrade.column_exists(env.cr, "slide_slide", "date_published"):
        openupgrade.rename_fields(env, _renamed_fields)
    slide_channel_partner_completion_date(env)
