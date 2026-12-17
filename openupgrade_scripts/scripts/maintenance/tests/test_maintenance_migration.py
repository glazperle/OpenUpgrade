from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestMaintenanceMigration(TransactionCase):
    def _request(self, name):
        return self.env["maintenance.request"].search([("name", "=", f"OU20 {name}")])

    def test_state(self):
        """Archive flag, done stage and kanban state become the state"""
        expected = {
            "normal": "normal",
            "blocked": "changes_requested",
            "ready": "approved",
            "repaired": "done",
            "cancelled": "cancelled",
        }
        for name, state in expected.items():
            self.assertEqual(self._request(name).state, state, name)
        self.assertEqual(self._request("repaired").stage_id.name, "OU20 repaired")

    def test_user_ids(self):
        """The technician of the request is kept, the equipment's is not added"""
        technician = self.env["res.users"].search([("login", "=", "ou20_technician")])
        self.assertEqual(self._request("normal").user_ids, technician)
        self.assertFalse(self._request("no technician").user_ids)

    def test_instructions(self):
        """The Slide link goes into the text, the PDF is an ordinary attachment"""
        text = self._request("slide").instruction_text
        self.assertIn('href="https://example.com/slides?a=1&amp;b=2"', text)
        script = self._request("script").instruction_text
        self.assertIn("javascript:alert(1)", script)
        self.assertNotIn("href", script)
        pdf = self._request("pdf")
        attachment = self.env["ir.attachment"].search(
            [("res_model", "=", "maintenance.request"), ("res_id", "=", pdf.id)]
        )
        self.assertEqual(len(attachment), 1)
        self.assertTrue(attachment.name.endswith(".pdf"))
        self.assertEqual(bytes(attachment.raw), b"%PDF-1.4 OU20")
