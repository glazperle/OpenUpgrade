from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestProductMigration(TransactionCase):
    def _template(self, name):
        return self.env["product.template"].search([("name", "=", name)])

    def _ptav(self, template, name):
        return template.attribute_line_ids.product_template_value_ids.filtered(
            lambda v: v.name == name
        )

    def test_excluded_value_ids(self):
        """Exclusions within the template are kept, others are gone"""
        shirt = self._template("OU20 shirt")
        red = self._ptav(shirt, "OU20 red")
        self.assertEqual(red.excluded_value_ids, self._ptav(shirt, "OU20 M"))
        self.assertFalse(
            self._ptav(self._template("OU20 cap"), "OU20 M").excluded_value_ids
        )

    def test_lst_price(self):
        """The sales price of a variant is stored with the extra price"""
        shirt = self._template("OU20 shirt")
        red = self._ptav(shirt, "OU20 red")
        for variant in shirt.with_context(active_test=False).product_variant_ids:
            self.env.cr.execute(
                "SELECT lst_price FROM product_product WHERE id = %s", (variant.id,)
            )
            stored = self.env.cr.fetchone()[0]
            expected = (
                105 if red in variant.product_template_attribute_value_ids else 100
            )
            self.assertEqual(stored, expected)

    def test_barcode(self):
        """The template takes the barcode of its only active variant"""
        self.assertEqual(self._template("OU20 single active").barcode, "OU20-BARCODE-1")
        archived = self.env["product.template"].search(
            [("name", "=", "OU20 archived single"), ("active", "=", False)]
        )
        self.assertEqual(archived.barcode, "OU20-BARCODE-2")

    def test_supplierinfo_uom(self):
        """The unit of a supplier price is kept"""
        seller = self._template("OU20 shirt").seller_ids
        self.assertEqual(seller.uom_id, self.env.ref("uom.product_uom_dozen"))

    def test_pricelist(self):
        """Prices stay the same; percentage is a discount, formula a markup"""
        pricelist = self.env["product.pricelist"].search(
            [("name", "=", "OU20 pricelist")]
        )
        expected_kinds = ["discount", "markup", "markup", "markup"]
        for i, kind in enumerate(expected_kinds):
            product = self.env["product.product"].search(
                [("name", "=", f"OU20 priced {i}")]
            )
            item = pricelist.item_ids.filtered(lambda r, p=product: r.product_id == p)
            self.assertEqual(item.compute_price, kind)
            price = round(pricelist._get_product_price(product, 1.0), 2)
            self.env.cr.execute(
                "SELECT value FROM ir_config_parameter WHERE key = %s",
                (f"ou20.product.price.{product.name}",),
            )
            self.assertEqual(price, float(self.env.cr.fetchone()[0]))
        rule = pricelist.item_ids.filtered(lambda r: r.compute_price == "discount")
        self.assertEqual(rule.price_discount, 10)
        self.assertTrue(rule.is_plain_discount)
