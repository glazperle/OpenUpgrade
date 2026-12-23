from odoo import Command

env = locals().get("env")
ICP = env["ir.config_parameter"]
KEY = "openupgrade_test_website_sale.ids"
# a 1x1 png
IMAGE = (
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR4nGNgYGD4DwABBAEAwS2O"
    "UAAAAABJRU5ErkJggg=="
)
if not ICP.get_param(KEY):
    website = env["website"].search([], order="id", limit=1)
    website.write(
        {
            "prevent_zero_price_sale": True,
            "send_abandoned_cart_email": True,
            "contact_us_button_url": "/ou20-contact",
        }
    )
    env["product.public.category"].create(
        {"name": "OU20 category", "website_id": website.id, "show_category_title": True}
    )
    # a product with two variants, one with its own image
    color = env["product.attribute"].create(
        {
            "name": "OU20 shop color",
            "value_ids": [
                Command.create({"name": "red"}),
                Command.create({"name": "blue"}),
            ],
        }
    )
    template = env["product.template"].create(
        {
            "name": "OU20 shop shirt",
            "is_published": True,
            "attribute_line_ids": [
                Command.create(
                    {
                        "attribute_id": color.id,
                        "value_ids": [Command.set(color.value_ids.ids)],
                    }
                )
            ],
        }
    )
    red = template.product_variant_ids.filtered(
        lambda p: p.product_template_attribute_value_ids.name == "red"
    )
    image = env["product.image"].create(
        {"name": "OU20 red", "product_variant_id": red.id, "image_1920": IMAGE}
    )
    document = env["product.document"].create(
        {
            "name": "OU20 leaflet",
            "res_model": "product.template",
            "res_id": template.id,
            "datas": IMAGE,
            "shown_on_product_page": True,
        }
    )
    # the same product in the wishlist of a partner on two websites
    partner = env["res.partner"].create({"name": "OU20 shop customer"})
    websites = env["website"].search([], order="id", limit=2)
    if len(websites) < 2 and "product.wishlist" in env:
        websites |= env["website"].create({"name": "OU20 second website"})
    # product.wishlist comes with website_sale_wishlist in v19
    if "product.wishlist" in env:
        ICP.set_param("openupgrade_test_website_sale.wishlist", "1")
    for website_id in websites.ids if "product.wishlist" in env else []:
        env["product.wishlist"].create(
            {
                "partner_id": partner.id,
                "product_id": red.id,
                "website_id": website_id,
            }
        )
    newest = env.ref("website_sale.dynamic_filter_newest_products")
    # the abandoned cart cron, switched off
    abandoned = env.ref("website_sale.ir_cron_send_availability_email")
    abandoned.active = False
    env["ir.config_parameter"].set_param(
        "openupgrade_test_website_sale.crons",
        "{},{}".format(
            abandoned.id,
            (
                env.ref("website_sale_stock.ir_cron_send_availability_email", False)
                or env["ir.cron"]
            ).id
            or 0,
        ),
    )
    ICP.set_param(
        KEY,
        ",".join(
            str(i)
            for i in (
                website.id,
                template.id,
                red.id,
                image.id,
                document.id,
                partner.id,
                newest.id,
            )
        ),
    )
DOCUMENTS_KEY = "openupgrade_test_website_sale.documents"
if not ICP.get_param(DOCUMENTS_KEY):
    # documents published on the page of a published product and shared in
    # sales, one shared in sales only, and a published document of a product
    # that is not published (v19 publishes no documents of variants)
    documents_template, unpublished_template = env["product.template"].create(
        [
            {"name": "OU20 shop documents", "is_published": True},
            {"name": "OU20 shop documents not published", "is_published": False},
        ]
    )
    documents = env["product.document"].create(
        [
            {
                "name": name,
                "res_model": res_model,
                "res_id": record.id,
                "datas": IMAGE,
                "shown_on_product_page": shown,
                "attached_on_sale": attached_on_sale,
            }
            for name, record, res_model, shown, attached_on_sale in (
                (
                    "OU20 published quotation",
                    documents_template,
                    "product.template",
                    True,
                    "quotation",
                ),
                (
                    "OU20 published order",
                    documents_template,
                    "product.template",
                    True,
                    "sale_order",
                ),
                (
                    "OU20 quotation only",
                    documents_template,
                    "product.template",
                    False,
                    "quotation",
                ),
                (
                    "OU20 published, product not published",
                    unpublished_template,
                    "product.template",
                    True,
                    "hidden",
                ),
            )
        ]
    )
    ICP.set_param(DOCUMENTS_KEY, ",".join(str(i) for i in documents.ids))
CART_KEY = "openupgrade_test_website_sale.cart_websites"
if not ICP.get_param(CART_KEY):
    # websites which hide the suggested products of the cart, customize them,
    # and customize the cart itself
    hidden, customized, cart = env["website"].create(
        [
            {"name": "OU20 cart suggestions hidden"},
            {"name": "OU20 cart suggestions customized"},
            {"name": "OU20 cart customized"},
        ]
    )
    suggested = env.ref("website_sale.suggested_products_list")
    suggested.with_context(website_id=hidden.id).active = False
    suggested.with_context(website_id=customized.id).arch = suggested.arch.replace(
        "Suggested accessories", "OU20 accessories"
    )
    cart_lines = env.ref("website_sale.cart_lines")
    cart_lines.with_context(website_id=cart.id).arch = cart_lines.arch.replace(
        'id="cart_products"', 'id="cart_products" data-ou20="1"'
    )
    ICP.set_param(CART_KEY, f"{hidden.id},{customized.id},{cart.id}")
# a translation of the cart recovery email, whose text v20 changes
env.cr.execute(
    """
    UPDATE mail_template
    SET subject = subject || jsonb_build_object('fr_FR', 'OU20 translation')
    WHERE id = %s
    """,
    (env.ref("website_sale.mail_template_sale_cart_recovery").id,),
)
env.cr.commit()
