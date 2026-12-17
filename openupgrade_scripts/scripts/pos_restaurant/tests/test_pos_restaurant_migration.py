from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestPosRestaurantMigration(TransactionCase):
    def _floor(self, name):
        return self.env["restaurant.floor"].search(
            [("name", "=", f"OU20 pos_restaurant {name}")]
        )

    def _tables(self):
        return {table.table_number: table for table in self._floor("colored").table_ids}

    def test_table_layout(self):
        """
        Test that position, size, shape and color of the tables are kept in their
        layout
        """
        layouts = {
            number: table.floor_plan_layout for number, table in self._tables().items()
        }
        self.assertEqual(
            layouts[1],
            {
                "left": 100,
                "top": 51,
                "width": 80,
                "height": 80,
                "shape": "square",
                "color": "#ff0000",
            },
        )
        self.assertEqual(
            layouts[2],
            {"left": 200, "top": 50, "width": 160, "height": 80, "shape": "rect"},
        )
        self.assertEqual(layouts[3]["shape"], "circle")
        self.assertEqual(layouts[3]["color"], "rgb(53,211,116)")
        self.assertEqual(layouts[4]["shape"], "oval")
        self.assertEqual((layouts[4]["width"], layouts[4]["height"]), (120, 70))

    def test_parent_side(self):
        """
        Test that linked tables stay on the side of their parent where v19 showed
        them
        """
        tables = self._tables()
        self.assertEqual(tables[2].parent_id, tables[1])
        self.assertEqual(tables[2].parent_side, "right")
        self.assertEqual(tables[1].parent_side, "left")
        self.assertEqual(tables[4].parent_side, "right")
        self.assertEqual(tables[5].parent_side, "bottom")
        self.assertFalse(tables[3].parent_side)

    def test_floor_layout(self):
        """
        Test that the background color and image v19 showed are kept in the layout
        of the floor, with the image as attachment of the floor that v20 accepts
        """
        floor = self._floor("colored")
        layout = floor.floor_plan_layout
        self.assertEqual(layout["bgColor"], "green")
        self.assertEqual(layout["bgColorOpacity"], 0.75)
        attachment = self.env["ir.attachment"].browse(layout["bgImage"]["id"])
        self.assertEqual(layout["bgImage"]["url"], f"/web/image/{attachment.id}")
        self.assertEqual(attachment.res_model, "restaurant.floor")
        self.assertEqual(attachment.res_id, floor.id)
        self.assertFalse(attachment.res_field)
        self.assertTrue(attachment.raw)
        # v19 drew neither a color that isn't a key of its palette nor
        # background_image
        self.assertFalse(self._floor("plain").floor_plan_layout)
