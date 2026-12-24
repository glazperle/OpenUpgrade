from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestWebsiteSaleMigration(TransactionCase):
    def setUp(self):
        super().setUp()
        stored = self.env["ir.config_parameter"].get_str(
            "openupgrade_test_website_sale.ids"
        )
        self.assertTrue(stored, "test data missing")
        (
            website_id,
            template_id,
            red_id,
            image_id,
            document_id,
            self.partner_id,
            self.newest_id,
        ) = (int(x) for x in stored.split(","))
        self.website = self.env["website"].browse(website_id)
        self.template = self.env["product.template"].browse(template_id)
        self.red = self.env["product.product"].browse(red_id)
        self.image = self.env["product.image"].browse(image_id)
        self.document = self.env["product.document"].browse(document_id)

    def test_website_settings(self):
        """Test that the renamed and reshaped shop settings keep their value"""
        self.assertTrue(self.website.prevent_sale)
        self.assertEqual(self.website.prevent_sale_for, "zero_price")
        self.assertTrue(self.website.send_abandoned_cart_followup)
        self.assertEqual(self.website.contact_us_link_url, "/ou20-contact")
        # a category of the website showed its title
        self.assertTrue(self.website.show_category_title)

    def test_variant_image(self):
        """
        Test that the image of a variant is an image of its template for the
        attribute value of the variant
        """
        self.assertEqual(self.image.product_tmpl_id, self.template)
        self.assertEqual(
            self.image.attribute_value_ids,
            self.red.product_template_attribute_value_ids,
        )
        self.assertTrue(self.image.has_attribute_value)
        self.assertEqual(self.red.variant_image_ids, self.image)
        blue = self.template.product_variant_ids - self.red
        self.assertFalse(blue.variant_image_ids)

    def test_document_product_page(self):
        """Test that a document published on the product page stays there"""
        self.assertEqual(self.document.attached_on_sale, "shown_on_product_page")

    def test_document_product_page_and_sale(self):
        """
        Test that a document published on the page of a published product and
        shared in sales (from the quotation or on confirmation) stays on the
        product page, and that a document not published, or of a product not
        published, keeps its value
        """
        stored = self.env["ir.config_parameter"].get_str(
            "openupgrade_test_website_sale.documents"
        )
        self.assertTrue(stored, "test data missing")
        quotation, order, unpublished, product_unpublished = self.env[
            "product.document"
        ].browse([int(x) for x in stored.split(",")])
        self.assertEqual(quotation.attached_on_sale, "shown_on_product_page")
        self.assertEqual(order.attached_on_sale, "shown_on_product_page")
        self.assertEqual(unpublished.attached_on_sale, "quotation")
        self.assertEqual(product_unpublished.attached_on_sale, "hidden")
        template = self.env["product.template"].browse(quotation.res_id)
        self.assertEqual(template._get_product_page_documents(), quotation | order)

    def test_cart_recovery_translation(self):
        """
        Test that the outdated translation of the cart recovery email is gone (the
        module's v20 translations are loaded after the migration script)
        """
        template = self.env.ref("website_sale.mail_template_sale_cart_recovery")
        self.env.flush_all()
        self.env.cr.execute(
            "SELECT subject->>'fr_FR' FROM mail_template WHERE id = %s", (template.id,)
        )
        self.assertNotIn("OU20 translation", self.env.cr.fetchone()[0] or "")

    def test_wishlist_once(self):
        """Test that the product is once in the wishlist of the partner"""
        if not self.env["ir.config_parameter"].get_str(
            "openupgrade_test_website_sale.wishlist"
        ):
            self.skipTest("website_sale_wishlist was not installed in v19")
        self.assertEqual(
            self.env["product.wishlist"]
            .with_context(active_test=False)
            .search_count(
                [
                    ("partner_id", "=", self.partner_id),
                    ("product_id", "=", self.red.id),
                ]
            ),
            1,
        )

    def test_snippet_filter_newest(self):
        """Test that the filter of the newest products keeps its id"""
        self.assertEqual(
            self.env.ref("website_sale.dynamic_filter_newest_arrivals").id,
            self.newest_id,
        )

    def test_published_date(self):
        """Test that a product published in v19 has a publication date"""
        self.assertTrue(self.template.is_published)
        self.assertTrue(self.template.published_date)

    def test_crons(self):
        """
        Test that the abandoned cart cron and the availability cron keep their
        records and state under the v20 xmlids
        """
        abandoned_id, availability_id = (
            int(x)
            for x in self.env["ir.config_parameter"]
            .get_str("openupgrade_test_website_sale.crons")
            .split(",")
        )
        abandoned = self.env.ref("website_sale.ir_cron_send_abandoned_email")
        self.assertEqual(abandoned.id, abandoned_id)
        self.assertFalse(abandoned.active)
        self.assertEqual(abandoned.code, "model._cron_send_abandoned_cart_email()")
        availability = self.env.ref("website_sale.ir_cron_send_availability_email")
        if availability_id:
            self.assertEqual(availability.id, availability_id)
        self.assertEqual(availability.code, "model._send_availability_email()")


@openupgrade_test
class TestWebsiteSaleMigrationCart(TransactionCase):
    """The state after the end-migration of website (post_install)"""

    test_tags = {"openupgrade", "post_install"}

    def test_suggested_products_list(self):
        """
        Test that the suggested products of the cart are a template of their
        own, on the websites too, and stay hidden where v19 hid them
        """
        View = self.env["ir.ui.view"].with_context(active_test=False)
        hidden_id, customized_id, cart_id = (
            int(x)
            for x in self.env["ir.config_parameter"]
            .get_str("openupgrade_test_website_sale.cart_websites")
            .split(",")
        )
        generic = self.env.ref("website_sale.suggested_products_list")
        copies = View.search(
            [("key", "=", generic.key), ("website_id", "!=", False)]
        ).grouped(lambda view: view.website_id.id)
        self.assertNotIn(cart_id, copies)
        for view in generic | copies[hidden_id] | copies[customized_id]:
            self.assertFalse(view.inherit_id)
            self.assertEqual(view.mode, "primary")
            self.assertTrue(view.active)
        self.assertIn('id="suggested_products"', generic.arch)
        self.assertNotIn("xpath", generic.arch)
        self.assertNotIn('id="suggested_products"', copies[hidden_id].arch)
        self.assertEqual(copies[customized_id].arch, generic.arch)
        # the customized cart keeps its v19 content and extension
        cart = View.search(
            [("key", "=", "website_sale.cart_lines"), ("website_id", "=", cart_id)]
        )
        self.assertIn("data-ou20", cart.arch)
        extension = View.search([("inherit_id", "=", cart.id)]).filtered(
            lambda view: (
                view.key == "website_sale.openupgrade_legacy_suggested_products_list"
            )
        )
        self.assertEqual(extension.mode, "extension")
        self.assertIn("xpath", extension.arch)
        self.env.ref("website_sale.cart_lines")._check_xml()

    def test_pricelist_access(self):
        """
        The pricelist rules of product are inactive as in a new install, the ones
        of website_sale replace them
        """
        for name in ("product_pricelist_comp_rule", "product_pricelist_item_comp_rule"):
            self.assertFalse(self.env.ref(f"product.{name}").active)
            self.assertTrue(self.env.ref(f"website_sale.{name}").active)
