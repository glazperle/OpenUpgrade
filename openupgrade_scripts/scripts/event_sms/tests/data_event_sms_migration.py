env = locals().get("env")
# a translation of the reminder body, which v20 changes, written directly as the
# language doesn't need to be installed
env.cr.execute(
    """
    UPDATE sms_template
    SET body = body || jsonb_build_object('fr_FR', 'OU20 translation')
    WHERE id = %s
    """,
    (env.ref("event_sms.sms_template_data_event_reminder").id,),
)
env.cr.commit()
