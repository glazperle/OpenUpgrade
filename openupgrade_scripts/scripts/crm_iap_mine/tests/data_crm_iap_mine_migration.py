env = locals().get("env")
Industry = env["crm.iap.lead.industry"]
real_estate = env.ref("crm_iap_mine.crm_iap_mine_industry_114")
staples = env.ref("crm_iap_mine.crm_iap_mine_industry_33")
media = env.ref("crm_iap_mine.crm_iap_mine_industry_86")
# made by hand: one with the name of a v20 industry, one without
chemicals = Industry.create({"name": "Chemicals", "reveal_ids": "28"})
own = Industry.create({"name": "OU20 industry", "reveal_ids": "999"})
Request = env["crm.iap.lead.mining.request"]
Request.create(
    {
        "name": "OU20 mining request",
        "search_type": "people",
        "industry_ids": [(6, 0, (real_estate | staples | chemicals | own).ids)],
    }
)
Request.create({"name": "OU20 media request", "industry_ids": [(6, 0, media.ids)]})
if "crm.reveal.rule" in env:
    Rule = env["crm.reveal.rule"]
    Rule.create({"name": "OU20 media rule", "industry_tag_ids": [(6, 0, media.ids)]})
    Rule.create(
        {
            "name": "OU20 mixed rule",
            "industry_tag_ids": [(6, 0, (media | chemicals).ids)],
        }
    )
    Rule.create({"name": "OU20 open rule"})
env.cr.commit()
