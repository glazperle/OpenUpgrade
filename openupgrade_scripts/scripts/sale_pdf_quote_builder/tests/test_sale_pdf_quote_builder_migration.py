from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestSalePdfQuoteBuilderMigration(TransactionCase):
    def test_inside_document(self):
        """
        Test that a document v19 put inside the quotation pdf is hidden from the
        customer and stays selected on the order line, before the quotation table
        """
        document = self.env["product.document"].search(
            [("name", "=", "OU20 inside document.pdf")]
        )
        self.assertEqual(document.attached_on_sale, "hidden")
        line = self.env["sale.order.line"].search(
            [("product_id.name", "=", "OU20 product with pdf")]
        )
        self.assertEqual(line.product_document_ids, document)
        self.assertIn(document, line.available_product_document_ids)
        before, _after = self.env[
            "ir.actions.report"
        ]._get_product_documents_before_and_after_quote(document)
        self.assertEqual(before, document)
