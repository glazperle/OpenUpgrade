env = locals().get("env")
# a portal user among the mail group administrators: the internal user group that
# v20 implies must not make the migration fail
env["res.users"].with_context(no_reset_password=True).create(
    {
        "name": "OU20 portal mail group administrator",
        "login": "ou20_portal_mail_group_admin",
        "group_ids": [
            (
                6,
                0,
                [
                    env.ref("base.group_portal").id,
                    env.ref("mail_group.group_mail_group_manager").id,
                ],
            )
        ],
    }
)
# a portal user in a group that implies the administrators of mail groups
admins = env["res.groups"].create(
    {
        "name": "OU20 mail group admins",
        "implied_ids": [(4, env.ref("mail_group.group_mail_group_manager").id)],
    }
)
env["res.users"].with_context(no_reset_password=True).create(
    {
        "name": "OU20 portal mail group administrator by group",
        "login": "ou20_portal_mail_group_admin_by_group",
        "group_ids": [(6, 0, [env.ref("base.group_portal").id, admins.id])],
    }
)
env.cr.commit()
