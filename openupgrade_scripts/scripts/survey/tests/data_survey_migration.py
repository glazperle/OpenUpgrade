env = locals().get("env")
env["survey.survey"].create(
    [
        {
            "title": f"OU20 certification {layout}",
            "certification": True,
            "scoring_type": "scoring_with_answers",
            "certification_report_layout": layout,
        }
        for layout in ("modern_gold", "classic_blue")
    ]
)
env.cr.commit()
