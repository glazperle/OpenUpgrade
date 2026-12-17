import base64

env = locals().get("env")
pdf = (
    b"%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n"
    b"2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj\n"
    b"3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 10 10]>>endobj\n"
    b"trailer<</Root 1 0 R>>\n%%EOF\n"
)
template = env["product.template"].create({"name": "OU20 product with pdf"})
document = env["product.document"].create(
    {
        "name": "OU20 inside document.pdf",
        "res_model": "product.template",
        "res_id": template.id,
        "datas": base64.b64encode(pdf),
        "mimetype": "application/pdf",
    }
)
env.cr.execute(
    "UPDATE product_document SET attached_on_sale='inside' WHERE id=%s",
    (document.id,),
)
order = env["sale.order"].create(
    {
        "partner_id": env["res.partner"].create({"name": "OU20 quotation customer"}).id,
        "order_line": [(0, 0, {"product_id": template.product_variant_id.id})],
    }
)
env.cr.execute(
    """
    INSERT INTO sale_order_line_product_document_rel
        (sale_order_line_id, product_document_id)
    VALUES (%s, %s)
    """,
    (order.order_line.id, document.id),
)
env.cr.commit()
