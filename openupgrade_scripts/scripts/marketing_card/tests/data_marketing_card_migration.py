env = locals().get("env")
env["res.lang"]._activate_lang("fr_FR")
responsible = (
    env["res.users"]
    .with_context(no_reset_password=True)
    .create(
        {
            "name": "OU20 card responsible",
            "login": "ou20_card_responsible",
            "lang": "fr_FR",
            "group_ids": [
                (6, 0, env.ref("marketing_card.marketing_card_group_user").ids)
            ],
        }
    )
)
partners = env["res.partner"].create(
    [{"name": "OU20 card partner 1"}, {"name": "OU20 card partner 2"}]
)
campaigns = env["card.campaign"].create(
    [
        {
            "name": "OU20 card campaign responsible",
            "user_id": responsible.id,
            "preview_record_ref": f"res.partner,{partners[0].id}",
            "content_header": "OU20 card header",
        },
        {
            "name": "OU20 card campaign default",
            "user_id": False,
            "preview_record_ref": f"res.partner,{partners[0].id}",
        },
    ]
)
env["card.card"].create(
    [
        {"campaign_id": campaign.id, "res_id": partner.id}
        for campaign in campaigns
        for partner in partners
    ]
)
env["mailing.mailing"].create(
    {
        "subject": "OU20 card mailing",
        "card_campaign_id": campaigns[0].id,
        "mailing_model_id": env.ref("base.model_res_partner").id,
    }
)
env.flush_all()
# a 1x1 png as v19 stores it (the preview is not rendered without wkhtmltoimage)
env.cr.execute(
    "UPDATE card_campaign SET image_preview=%s WHERE id=%s",
    (
        (
            b"iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR4nGNgYGD4DwAB"
            b"BAEAwS2OUAAAAABJRU5ErkJggg=="
        ),
        campaigns[0].id,
    ),
)
env.cr.commit()
