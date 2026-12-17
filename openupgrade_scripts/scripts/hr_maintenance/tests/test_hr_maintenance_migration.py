from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestHrMaintenanceMigration(TransactionCase):
    def test_equipment_assign_to(self):
        """Equipment assigned to an employee or a department stays assigned"""
        Equipment = self.env["maintenance.equipment"]
        laptop = Equipment.search([("name", "=", "OU20 laptop")])
        self.assertEqual(laptop.equipment_assign_to, "employee")
        self.assertEqual(laptop.employee_id.name, "OU20 equipment user")
        drill = Equipment.search([("name", "=", "OU20 drill")])
        self.assertEqual(drill.equipment_assign_to, "department")
        self.assertEqual(drill.department_id.name, "OU20 workshop")
