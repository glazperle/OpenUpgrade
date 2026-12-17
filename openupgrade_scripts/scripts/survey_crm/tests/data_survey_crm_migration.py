env = locals().get("env")
survey = env["survey.survey"].create({"title": "OU20 lead survey"})
env["crm.lead"].create(
    [
        {"name": "OU20 survey lead", "origin_survey_id": survey.id},
        {"name": "OU20 other lead"},
    ]
)
env.cr.commit()
