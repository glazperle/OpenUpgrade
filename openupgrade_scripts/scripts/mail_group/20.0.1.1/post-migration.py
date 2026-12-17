# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade


def remove_external_administrators(env):
    """
    The administrators of mail groups are internal users in v20 (the noupdate
    changes make the group imply base.group_user). Portal and public users can't be
    internal users as well, loading the change would fail: they leave the group,
    and the groups that imply it
    """
    manager = env.ref("mail_group.group_mail_group_manager", raise_if_not_found=False)
    external = [
        group.id
        for group in (
            env.ref("base.group_portal", raise_if_not_found=False),
            env.ref("base.group_public", raise_if_not_found=False),
        )
        if group
    ]
    if not manager or not external:
        return
    # the group and the groups implying it, directly or through other groups
    env.cr.execute(
        """
        WITH RECURSIVE managing AS (
            SELECT %s AS id
            UNION
            SELECT rel.gid FROM res_groups_implied_rel rel
            JOIN managing ON managing.id = rel.hid
        )
        DELETE FROM res_groups_users_rel rel
        WHERE rel.gid IN (SELECT id FROM managing) AND EXISTS (
            SELECT 1 FROM res_groups_users_rel external
            WHERE external.uid=rel.uid AND external.gid IN %s
        )
        RETURNING rel.uid
        """,
        (manager.id, tuple(external)),
    )
    user_ids = sorted({row[0] for row in env.cr.fetchall()})
    if user_ids:
        openupgrade.message(
            env.cr,
            "mail_group",
            "res_groups_users_rel",
            "gid",
            "Portal or public users %s removed from the mail group administrators "
            "(and the groups implying it), who are internal users in v20",
            user_ids,
        )
        env["res.users"].invalidate_model()
        env["res.groups"].invalidate_model()


@openupgrade.migrate()
def migrate(env, version):
    remove_external_administrators(env)
    openupgrade.load_data(env, "mail_group", "20.0.1.1/noupdate_changes.xml")
