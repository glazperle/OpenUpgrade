env = locals().get("env")
template = env.ref("auth_totp_mail.mail_template_totp_mail_code")
# a field of the template that v20 does not update, changed by a person
template.subject = "OU20 login code"
# a translation of the body that v20 changes, written directly as the language
# doesn't need to be installed
env.cr.execute(
    """
    UPDATE mail_template
    SET body_html=body_html || jsonb_build_object('fr_FR', '<p>OU20 translation</p>')
    WHERE id=%s
    """,
    (template.id,),
)
env.cr.commit()
