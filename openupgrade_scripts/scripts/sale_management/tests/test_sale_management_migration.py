from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestSaleManagementMigration(TransactionCase):
    def test_prepayment_without_online_payment(self):
        """
        Test that templates without online payment in v19 do not ask for a
        prepayment in v20, and that the others keep it
        """
        templates = self.env["sale.order.template"].search(
            [("name", "=like", "OU20 template %")]
        )
        self.assertEqual(len(templates), 2, "test data of the prepayment missing")
        self.assertEqual(
            {t.name: t.prepayment_percent for t in templates},
            {
                "OU20 template without payment": 0.0,
                "OU20 template with payment": 0.5,
            },
        )

    def test_company_default_template(self):
        """
        Test that the default quotation template of a company became a company
        default of the orders, unless eCommerce orders would get it as well
        """
        company = self.env["res.company"].search(
            [("name", "=", "OU20 template company")]
        )
        self.assertTrue(company, "test data of the default template missing")
        template = self.env["sale.order.template"].search(
            [("name", "=", "OU20 template without payment")]
        )
        default = (
            self.env["sale.order"]
            .with_company(company)
            .default_get(["sale_order_template_id"])
            .get("sale_order_template_id")
        )
        # during the update, modules loaded later are 'to upgrade'
        if self.env["ir.module.module"].search_count(
            [
                ("name", "=", "website_sale"),
                ("state", "in", ("installed", "to upgrade")),
            ]
        ):
            self.assertFalse(default)
        else:
            self.assertEqual(default, template.id)

    def test_menu_groups_v19_dropped(self):
        """
        Test that the v19 group of quotation templates is removed from the menu
        and that a group added by hand stays
        """
        menu = self.env.ref("sale_management.sale_order_template_menu")
        self.assertNotIn(
            "sale_management.group_sale_order_template",
            menu.group_ids.get_external_id().values(),
        )
        hand_added = self.env["res.groups"].search(
            [("name", "=", "OU20 hand-added quotation template menu group")]
        )
        self.assertTrue(hand_added, "test data of the menu groups missing")
        self.assertIn(hand_added, menu.group_ids)

    def test_template_line_leftover_columns(self):
        """
        Test that price and discount left over from v13 do not come back
        """
        line = (
            self.env["sale.order.template"]
            .search([("name", "=", "OU20 left over")])
            .sale_order_template_line_ids
        )
        self.assertEqual(len(line), 1)
        self.assertEqual(line.price_unit, 0)
        self.assertEqual(line.discount, 0)
