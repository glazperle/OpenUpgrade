env = locals().get("env")
if not env["res.users"].search_count([("login", "=", "ou20_calendar_user")]):
    user = env["res.users"].create(
        {"name": "OU20 calendar user", "login": "ou20_calendar_user"}
    )
    env["res.users.settings"]._find_or_create_for_user(
        user
    ).calendar_default_privacy = "confidential"
    # a group added by hand to a menu whose v19 group is dropped stays
    hand_added_group = env["res.groups"].create(
        {"name": "OU20 hand-added calendar menu group"}
    )
    env.ref("calendar.mail_menu_calendar").group_ids = [(4, hand_added_group.id)]
    # attendee filters of the calendar view, one of them unchecked
    checked, unchecked = env["res.partner"].create(
        [{"name": "OU20 checked attendee"}, {"name": "OU20 unchecked attendee"}]
    )
    filters = env["calendar.filters"].create(
        [
            {"user_id": user.id, "partner_id": checked.id},
            {"user_id": user.id, "partner_id": unchecked.id, "partner_checked": False},
        ]
    )
    env["ir.config_parameter"].set_param(
        "openupgrade_test_calendar.filter_ids", ",".join(str(i) for i in filters.ids)
    )
# a translation of a template body that v20 changes, written directly as the
# language doesn't need to be installed
env.cr.execute(
    """
    UPDATE mail_template
    SET body_html=body_html || jsonb_build_object('fr_FR', '<p>OU20 translation</p>')
    WHERE id=%s
    """,
    (env.ref("calendar.calendar_template_meeting_update").id,),
)
env.cr.commit()
# translations of texts that v20 changes, written directly as the language doesn't
# need to be installed
for xml_id in ("calendar.subtype_invitation",):
    env.cr.execute(
        """
        UPDATE mail_message_subtype
        SET name=COALESCE(name, '{}'::jsonb)
            || jsonb_build_object('fr_FR', 'OU20 translation')
        WHERE id=%s
        """,
        (env.ref(xml_id).id,),
    )
env.cr.commit()
