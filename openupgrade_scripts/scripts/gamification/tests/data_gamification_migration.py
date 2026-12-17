env = locals().get("env")
# a translation of the badge email body, which v20 changes, written directly as the
# language doesn't need to be installed
env.cr.execute(
    """
    UPDATE mail_template
    SET body_html = body_html || jsonb_build_object('fr_FR', '<p>OU20 translation</p>')
    WHERE id = %s
    """,
    (env.ref("gamification.email_template_badge_received").id,),
)
env.cr.commit()
