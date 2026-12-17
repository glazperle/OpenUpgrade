env = locals().get("env")
# a translation of a template body that v20 changes, written directly as the
# language doesn't need to be installed
template = env.ref("auth_signup.set_password_email")
env.cr.execute(
    """
    UPDATE mail_template
    SET body_html=body_html || jsonb_build_object('fr_FR', '<p>OU20 translation</p>')
    WHERE id=%s
    """,
    (template.id,),
)
env.cr.commit()
