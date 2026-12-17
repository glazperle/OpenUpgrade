# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade


def product_document_form_field_ids(env):
    """
    v19 read the form fields of 'inside' documents only, v20 of every pdf of a
    product, which can all go into the quotation pdf now: read them for the others.
    A pdf v20 can't read keeps no form fields, as before
    """
    documents = env["product.document"].search(
        [
            ("type", "=", "binary"),
            ("mimetype", "=like", "%pdf"),
            ("form_field_ids", "=", False),
        ]
    )
    for document in documents:
        try:
            with env.cr.savepoint():
                document._compute_form_field_ids()
                env.flush_all()
        except Exception as error:  # noqa: BLE001 - any pdf v20 can't read
            env.invalidate_all()
            openupgrade.message(
                env.cr,
                "sale_pdf_quote_builder",
                "product_document",
                "form_field_ids",
                "Form fields of document %s not read: %s",
                document.id,
                error,
            )


@openupgrade.migrate()
def migrate(env, version):
    product_document_form_field_ids(env)
