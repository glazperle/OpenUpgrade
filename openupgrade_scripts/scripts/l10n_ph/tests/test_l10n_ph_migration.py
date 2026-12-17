from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestL10nPhMigration(TransactionCase):
    def _company(self, name):
        company = self.env["res.company"].search([("name", "=", name)])
        self.assertTrue(company, f"test data missing: {name}")
        return company

    def test_rdo(self):
        """The RDO of the company partner is the RDO of the company"""
        self.assertEqual(self._company("OU20 PH company").l10n_ph_rdo, "050")

    def test_vat_registered(self):
        """Companies with VAT on their sales are VAT registered"""
        self.assertTrue(self._company("OU20 PH company").l10n_ph_is_vat_registered)
        self.assertFalse(
            self._company("OU20 PH exempt company").l10n_ph_is_vat_registered
        )
        self.assertTrue(
            self._company("OU20 PH invoiced company").l10n_ph_is_vat_registered
        )

    def test_vat_registered_branch(self):
        """A main company and its branches get one flag from all their sales"""
        self.assertTrue(self._company("OU20 PH branch").l10n_ph_is_vat_registered)
        self.assertFalse(
            self._company("OU20 PH exempt branch").l10n_ph_is_vat_registered
        )
        self.assertTrue(
            self._company("OU20 PH group company").l10n_ph_is_vat_registered
        )
        self.assertTrue(
            self._company("OU20 PH selling branch").l10n_ph_is_vat_registered
        )

    def test_name_parts(self):
        """Name parts that differ from the split of the name are kept in a note"""
        Partner = self.env["res.partner"]
        kept = Partner.search([("name", "=", "OU20 Juan Miguel dela Cruz")])
        same = Partner.search([("name", "=", "OU20 Jose Rizal")])
        self.assertTrue(kept and same, "test data missing")
        note = kept.message_ids.filtered(lambda m: "Name parts" in (m.body or ""))
        self.assertEqual(len(note), 1)
        self.assertIn("Santos", note.body)
        self.assertFalse(
            same.message_ids.filtered(lambda m: "Name parts" in (m.body or ""))
        )
