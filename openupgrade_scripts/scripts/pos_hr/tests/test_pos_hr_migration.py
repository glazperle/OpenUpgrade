from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestPosHrMigration(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        configs = cls.env["pos.config"].search([("name", "=like", "OU20 pos_hr %")])
        cls.configs = {config.name.split()[-1]: config for config in configs}
        employees = (
            cls.env["hr.employee"]
            .with_context(active_test=False)
            .search([("name", "=like", "OU20 pos_hr %")])
        )
        cls.employees = {employee.name.split()[-1]: employee for employee in employees}

    def test_renamed_levels(self):
        """
        Test that the employees keep the role v19 gave them under the new names
        """
        config = self.configs["listed"]
        employees = self.employees
        self.assertEqual(config.cashier_employee_ids, employees["basic"])
        self.assertIn(employees["advanced"], config.manager_employee_ids)
        self.assertIn(employees["boss"], config.manager_employee_ids)
        self.assertEqual(
            config.restrictive_employee_ids, employees["minimal"] | employees["both"]
        )
        for old_field, new_field in (
            ("basic", "cashier"),
            ("advanced", "manager"),
            ("minimal", "restrictive"),
        ):
            self.assertFalse(
                self.env.ref(
                    f"pos_hr.field_pos_config__{old_field}_employee_ids",
                    raise_if_not_found=False,
                )
            )
            self.assertEqual(
                self.env.ref(f"pos_hr.field_pos_config__{new_field}_employee_ids").name,
                f"{new_field}_employee_ids",
            )

    def test_all_employees(self):
        """
        Test that a basic list without active employees, which let all employees
        log in, lists the other employees of the company as cashiers
        """
        employees = self.employees
        for name in ("all", "archivedonly"):
            config = self.configs[name]
            cashiers = config.cashier_employee_ids
            self.assertIn(employees["basic"], cashiers)
            self.assertIn(employees["other"], cashiers)
            self.assertNotIn(employees["archived"], cashiers)
            self.assertNotIn(employees["advanced"], cashiers)
            self.assertNotIn(employees["minimal"], cashiers)
            self.assertNotIn(employees["manager"], cashiers)
            self.assertIn(employees["manager"], config.manager_employee_ids)
            self.assertIn(employees["advanced"], config.manager_employee_ids)
            self.assertEqual(config.restrictive_employee_ids, employees["minimal"])

    def test_without_employee_login(self):
        """
        Test that configurations without employee login are left as they are
        """
        self.assertFalse(self.configs["off"].cashier_employee_ids)
