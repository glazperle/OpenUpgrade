# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade

_menu_groups_dropped = [
    # (menu module, menu name, group module, group name)
    ("calendar", "mail_menu_calendar", "base", "group_user"),
    ("calendar", "calendar_menu_config", "base", "group_no_one"),
    ("calendar", "calendar_menu_config", "base", "group_system"),
    ("calendar", "calendar_submenu_reminders", "base", "group_no_one"),
    ("calendar", "menu_calendar_alarm", "base", "group_no_one"),
]


def calendar_calendar_default_privacy(env):
    """
    The default privacy of a user's events moves from res.users.settings to the
    user's primary calendar (new in v20), whose default comes from the system
    parameter. Create the primary calendars of users with an own setting and keep
    their privacy
    """
    cr = env.cr
    cr.execute(
        """
        SELECT res_users_settings.user_id
        FROM res_users_settings
        JOIN res_users ON res_users.id=res_users_settings.user_id
        WHERE res_users_settings.calendar_default_privacy IS NOT NULL
        AND NOT res_users.share
        """
    )
    users = env["res.users"].sudo().browse([row[0] for row in cr.fetchall()])
    users.filtered(
        lambda user: not user.primary_calendar_id
    )._generate_primary_calendar()
    env.flush_all()
    openupgrade.logged_query(
        cr,
        """
        UPDATE calendar_calendar
        SET calendar_default_privacy=res_users_settings.calendar_default_privacy
        FROM res_users
        JOIN res_users_settings ON res_users_settings.user_id=res_users.id
        WHERE res_users.primary_calendar_id=calendar_calendar.id
        AND res_users_settings.calendar_default_privacy IS NOT NULL
        AND NOT res_users.share
        AND calendar_calendar.calendar_default_privacy
            IS DISTINCT FROM res_users_settings.calendar_default_privacy
        """,
    )
    env["calendar.calendar"].invalidate_model(["calendar_default_privacy"])


def ir_ui_menu_dropped_groups(env):
    """
    Loading a menuitem only links its groups: remove the groups the v19 data put
    on menus of this module and the v20 data doesn't, on menus loaded again
    """
    openupgrade.logged_query(
        env.cr,
        """
        DELETE FROM ir_ui_menu_group_rel rel
        USING ir_model_data menu, ir_model_data grp
        WHERE menu.model='ir.ui.menu' AND menu.res_id=rel.menu_id
        AND NOT COALESCE(menu.noupdate, FALSE)
        AND grp.model='res.groups' AND grp.res_id=rel.gid
        AND (menu.module, menu.name, grp.module, grp.name) IN %s
        """,
        (tuple(_menu_groups_dropped),),
    )


def calendar_filters_active(env):
    """
    partner_checked is gone: in v20 active tells whether the attendee filter of
    the calendar view is checked (unchecked filters are deactivated, not
    removed). A v19 filter that was unchecked is deactivated
    """
    if not openupgrade.column_exists(env.cr, "calendar_filters", "partner_checked"):
        return
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE calendar_filters SET active = FALSE
        WHERE active AND NOT partner_checked
        """,
    )


@openupgrade.migrate()
def migrate(env, version):
    openupgrade.load_data(env, "calendar", "20.0.1.1/noupdate_changes.xml")
    openupgrade.delete_record_translations(
        env.cr, "calendar", ["subtype_invitation"], ["name"]
    )
    openupgrade.delete_record_translations(
        env.cr,
        "calendar",
        ["calendar_template_delete_event"],
        ["body_html", "name", "subject"],
    )
    openupgrade.delete_record_translations(
        env.cr,
        "calendar",
        [
            "calendar_template_meeting_changedate",
            "calendar_template_meeting_invitation",
            "calendar_template_meeting_reminder",
            "calendar_template_meeting_update",
        ],
        ["body_html"],
    )
    calendar_calendar_default_privacy(env)
    ir_ui_menu_dropped_groups(env)
    calendar_filters_active(env)
