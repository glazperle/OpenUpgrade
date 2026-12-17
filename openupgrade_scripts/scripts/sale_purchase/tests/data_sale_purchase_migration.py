env = locals().get("env")
vendor = env["res.partner"].create({"name": "OU20 subcontractor"})


def service(name, **values):
    return env["product.template"].create(
        {
            "name": name,
            "type": "service",
            "seller_ids": [(0, 0, {"partner_id": vendor.id, "price": 10.0})],
            **values,
        }
    )


service("OU20 subcontracted service", service_to_purchase=True)
service(
    "OU20 subcontracted, not purchased", service_to_purchase=True, purchase_ok=False
)
service("OU20 not subcontracted")
# the vendor was removed afterwards (no check on the template)
service("OU20 subcontracted, no vendor", service_to_purchase=True).seller_ids.unlink()
# subcontracted for the second company only
other = service("OU20 subcontracted elsewhere")
second_company = env["res.company"].create({"name": "OU20 sale_purchase company"})
other.with_company(second_company).service_to_purchase = True
# another service tracking next to the subcontracting
tracking = env["product.template"]._fields["service_tracking"].get_values(env)
if "repair" in tracking:
    service(
        "OU20 subcontracted repair", service_to_purchase=True, service_tracking="repair"
    )
env.cr.commit()
