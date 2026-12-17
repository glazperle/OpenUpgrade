from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestProjectTodoMigration(TransactionCase):
    def test_noupdate_changes(self):
        """
        Test that the noupdate changes of the onboarding template are loaded
        """
        view = self.env.ref("project_todo.todo_user_onboarding")
        self.assertIn('name="shortcut_section"', view.arch_db)

    def test_outdated_translations_deleted(self):
        """
        Test that the outdated translations of the texts changed by the noupdate
        changes are gone (the module's v20 translations are loaded after the
        migration script)
        """
        self.env.flush_all()
        for xml_id in ("project_todo.todo_user_onboarding",):
            self.env.cr.execute(
                "SELECT arch_db->>'fr_FR' FROM ir_ui_view WHERE id=%s",
                (self.env.ref(xml_id).id,),
            )
            self.assertNotIn("OU20 translation", self.env.cr.fetchone()[0] or "")
