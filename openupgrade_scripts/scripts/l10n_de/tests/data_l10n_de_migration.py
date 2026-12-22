env = locals().get("env")

# creating a company installs the localization of its country: one is installed
# already, the other country has none
env["res.company"].create(
    {
        "name": "OU20 German company",
        "country_id": env.ref("base.de").id,
        "company_registry": "HRB 12345",
    }
)
env["res.company"].create(
    {
        "name": "OU20 other company",
        "country_id": env.ref("base.aq").id,
        "company_registry": "12345",
    }
)
env.cr.commit()
