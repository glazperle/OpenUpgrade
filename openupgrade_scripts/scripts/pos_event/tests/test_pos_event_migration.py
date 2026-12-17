from psycopg2 import sql

from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestPosEventMigration(TransactionCase):
    def test_uuid(self):
        """
        Test that each registration and each answer got its own uuid
        """
        registrations = self.env["event.registration"].search(
            [("event_id.name", "=", "OU20 pos_event event")]
        )
        self.assertEqual(len(registrations), 2)
        answers = registrations.registration_answer_ids
        self.assertEqual(len(answers), 2)
        for records in (registrations, answers):
            uuids = records.mapped("uuid")
            self.assertTrue(all(uuids))
            self.assertEqual(len(set(uuids)), 2)
        for table in ("event_registration", "event_registration_answer"):
            self.env.cr.execute(
                sql.SQL(
                    "SELECT COUNT(*), COUNT(DISTINCT uuid), COUNT(uuid) FROM {table}"
                ).format(table=sql.Identifier(table))
            )
            total, distinct, filled = self.env.cr.fetchone()
            self.assertEqual(total, distinct)
            self.assertEqual(total, filled)
