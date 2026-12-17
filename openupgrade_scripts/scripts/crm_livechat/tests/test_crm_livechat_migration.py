from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestCrmLivechatMigration(TransactionCase):
    def test_create_lead_and_forward(self):
        """'Create Lead & Forward' is a 'Create Lead' step and a forward step"""
        script = self.env["chatbot.script"].search([("title", "=", "OU20 lead bot")])
        steps = script.script_step_ids.sorted(lambda s: (s.sequence, s.id))
        self.assertEqual(
            steps.mapped("step_type"),
            ["text", "question_selection", "create_lead", "forward_operator", "text"],
        )
        self.assertEqual(steps.mapped("sequence"), [1, 2, 3, 4, 5])
        quote = steps[1].answer_ids.filtered(lambda a: a.name == "A quote")
        self.assertIn("Let me find a salesperson", steps[2].message)
        self.assertEqual(steps[3].triggering_answer_ids, quote)
        self.assertEqual(steps[3].operator_expertise_ids.name, "OU20 sales")
        self.assertTrue(steps[4].is_forward_operator_child)
        forwarded = self.env["discuss.channel"].search(
            [("name", "=", "OU20 forwarded")]
        )
        self.assertEqual(forwarded.chatbot_current_step_id, steps[3])
