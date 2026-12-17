env = locals().get("env")
partner = env["res.partner"].create(
    {"name": "OU20 DK partner", "country_id": env.ref("base.dk").id}
)
partner.invoice_edi_format = "oioubl_201"
env.cr.commit()
