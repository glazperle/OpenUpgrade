env = locals().get("env")
# a translation of a template body that v20 changes, written directly as the
# language doesn't need to be installed
env.cr.execute(
    """
    UPDATE sms_template
    SET body=body || jsonb_build_object('fr_FR', 'OU20 translation')
    WHERE id=%s
    """,
    (env.ref("stock_sms.sms_template_data_stock_delivery").id,),
)
env.cr.commit()
