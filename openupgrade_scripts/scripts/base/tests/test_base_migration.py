from odoo.tests import TransactionCase, tagged

from odoo.addons.openupgrade_framework import openupgrade_test


@tagged("-at_install", "post_install")
@openupgrade_test
class TestBaseMigration(TransactionCase):
    def test_ir_access(self):
        """
        Test that manual ir.model.access/ir.rule records have been migrated correctly
        """
        expected_access = (
            (self.env["res.groups"], "r", False),
            (self.env["res.groups"], "d", "[('create_uid', '=', user.id)]"),
            (self.env.ref("base.group_user"), "cru", "[('create_uid', '=', user.id)]"),
            (self.env.ref("base.group_erp_manager"), "u", "[(1, '=', 1)]"),
            (self.env.ref("base.group_system"), "d", "[(1, '=', 1)]"),
            (self.env.ref("base.group_portal"), "ru", "[('create_uid', '=', user.id)]"),
            # the rule with the faulty domain denies deleting instead of vanishing
            (
                self.env["res.groups"],
                "d",
                (
                    "[(1, '=', 1)] if user.has_group('base.group_system') "
                    "else [(0, '=', 1)]"
                ),
            ),
        )
        test_model_access = self.env["ir.access"].search(
            [
                ("model_id.model", "=", "x_v19_base_test_model"),
            ]
        )
        self.assertItemsEqual(
            expected_access,
            test_model_access.mapped(lambda x: (x.group_id, x.operation, x.domain)),
        )
        expected_access2 = ((self.env.ref("base.group_everyone"), "r", False),)
        test_model_access2 = self.env["ir.access"].search(
            [
                ("model_id.model", "=", "x_v19_base_test_model2"),
            ]
        )
        self.assertItemsEqual(
            expected_access2,
            test_model_access2.mapped(lambda x: (x.group_id, x.operation, x.domain)),
        )

    def test_ir_access_custom_group_in_module_rule(self):
        """
        Test that a module rule restricting a custom group with manual model access
        restricts the migrated permission, instead of it allowing all records
        """
        custom_group = (
            self.env["res.groups"]
            .with_context(lang="en_US")
            .search([("name", "=", "OU20 custom group")])
        )
        self.assertEqual(len(custom_group), 1)
        access = self.env["ir.access"].search(
            [("model_id.model", "=", "x_v19_base_test_model3")]
        )
        # the group implying it gets no permission of its own: an empty one would
        # allow all records, the implied group's permission grants the same as in v19
        self.assertItemsEqual(
            [(custom_group, "crud", "[('create_uid', '=', user.id)]")],
            access.mapped(lambda x: (x.group_id, x.operation, x.domain)),
        )
        implying = (
            self.env["res.groups"]
            .with_context(lang="en_US")
            .search([("name", "=", "OU20 custom group implying")])
        )
        self.assertIn(custom_group, implying.all_implied_ids)

    def test_menu_groups_v19_dropped(self):
        """
        Test that groups the v19 data put on base menus are removed where the v20 data
        doesn't have them, that groups added by hand stay, and that administrators
        keep the partner manager group without the v19 implication
        """
        menu = self.env.ref("base.ir_model_data_menu")
        self.assertNotIn(self.env.ref("base.group_no_one"), menu.group_ids)
        hand_added = (
            self.env["res.groups"]
            .with_context(lang="en_US")
            .search([("name", "=", "OU20 hand-added menu group")])
        )
        self.assertEqual(len(hand_added), 1)
        self.assertIn(hand_added, menu.group_ids)
        partner_manager = self.env.ref("base.group_partner_manager")
        system = self.env.ref("base.group_system")
        self.assertNotIn(partner_manager, system.implied_ids)
        self.assertIn(partner_manager, system.all_implied_ids)
        self.assertIn(partner_manager, self.env.ref("base.user_admin").all_group_ids)

    def test_ir_actions_client(self):
        """
        Test that ir.actions.client#params_store has been converted
        """
        action = self.env["ir.actions.client"].search(
            [("name", "=", "Test action for params_store")]
        )
        self.assertEqual(action.params["some"], "value")

    def test_user_role_assignment(self):
        """
        Test that previous base.group_user members are regular users
        """
        user = self.env["res.users"].search([("login", "=", "test_user_v19")])
        self.assertEqual(user.role, "regular_user")
        self.assertIn(self.env.ref("base.group_user_regular"), user.group_ids)
        self.assertNotIn(
            self.env.ref("base.group_user_regular"),
            self.env.ref("base.user_admin").group_ids,
        )

    def test_ir_access_faulty_restriction(self):
        """
        Test that a restriction that fails validation keeps restricting, with its
        original domain in the note
        """
        access = self.env["ir.access"].search(
            [
                ("model_id.model", "=", "x_v19_base_test_model"),
                ("domain", "like", "base.group_system"),
            ]
        )
        self.assertEqual(len(access), 1)
        self.assertFalse(access.group_id)
        self.assertTrue(access.active)
        self.assertIn("create_uid2", access.note)

    def test_is_company_kept(self):
        """
        Test that a company without tax id stays a company and the v19 value is kept
        """
        company = self.env["res.partner"].search(
            [("name", "=", "OU20 company without tax id")]
        )
        self.assertTrue(company.is_company)
        self.env.cr.execute(
            "SELECT openupgrade_legacy_20_0_is_company FROM res_partner WHERE id=%s",
            (company.id,),
        )
        self.assertTrue(self.env.cr.fetchone()[0])
        contact = self.env["res.partner"].search(
            [("name", "=", "OU20 contact of company")]
        )
        self.assertFalse(contact.is_company)
        self.assertEqual(contact.commercial_partner_id, company)

    def test_api_key_without_scope(self):
        """
        Test that a v19 API key without scope still logs in over RPC
        """
        key = self.env["ir.config_parameter"].sudo().get_str("openupgrade.test_api_key")
        user = self.env["res.users"].search([("login", "=", "test_user_v19")])
        self.assertTrue(key)
        self.assertEqual(
            self.env["res.users.apikeys"]._check_credentials(scope="rpc", key=key),
            user.id,
        )

    def test_no_module_left_to_upgrade(self):
        """
        Test that no module stays to upgrade or to install, e.g. modules that v20
        doesn't ship
        """
        # themes have no migration in OpenUpgrade (the CI leaves them out)
        modules = self.env["ir.module.module"].search(
            [
                ("state", "in", ("to upgrade", "to install")),
                ("name", "not like", "theme_%"),
            ]
        )
        self.assertFalse(modules.mapped("name"))

    def test_removed_modules_inactive(self):
        """
        Test that the views, scheduled actions and menus of modules without code in
        v20 are archived and their actions unbound
        """
        removed = self.env["ir.module.module"].search(
            [
                (
                    "name",
                    "in",
                    [
                        "account_peppol_advanced_fields",
                        "delivery_mondialrelay",
                        "transifex",
                        "l10n_tr_nilvera_einvoice",
                    ],
                ),
                ("state", "=", "uninstalled"),
            ]
        )
        if not removed:
            self.skipTest("no module without code was installed in v19")
        data = self.env["ir.model.data"].search(
            [
                ("module", "in", removed.mapped("name")),
                ("model", "in", ["ir.ui.view", "ir.cron", "ir.ui.menu"]),
            ]
        )
        for record in data:
            self.assertFalse(
                self.env[record.model]
                .with_context(active_test=False)
                .browse(record.res_id)
                .active,
                record.complete_name,
            )
        self.assertFalse(
            self.env["ir.actions.server"].search(
                [
                    (
                        "id",
                        "in",
                        self.env["ir.model.data"]
                        .search(
                            [
                                ("module", "in", removed.mapped("name")),
                                ("model", "=", "ir.actions.server"),
                            ]
                        )
                        .mapped("res_id"),
                    ),
                    ("binding_model_id", "!=", False),
                ]
            )
        )

    def test_peppol_advanced_fields(self):
        """
        Test that values of account_peppol_advanced_fields are in the custom fields
        that v20 reads for the same Peppol elements
        """
        if "account.move" not in self.env:
            self.skipTest("account is not installed")
        move = self.env["account.move"].search([("ref", "=", "OU20 peppol advanced")])
        if not move:
            self.skipTest("account_peppol_advanced_fields was not installed in v19")
        self.assertEqual(
            move["x_studio_peppol_contract_document_reference_id"], "OU20-CONTRACT"
        )
        self.assertEqual(move["x_studio_peppol_accounting_cost"], "OU20-COST")
        self.assertNotIn("x_studio_peppol_project_reference_id", move._fields)

    def test_bank_account_has_clearing_label(self):
        """
        Test that bank accounts have clearing_label_id assigned
        """
        self.assertFalse(
            self.env["res.partner.bank"].search([("clearing_label_id", "=", False)])
        )

    def test_qweb_views_t_esc(self):
        """
        Test that views v20 does not reload (module views marked noupdate, views
        without xmlid) and their extensions use t-out instead of t-esc
        """
        view = self.env.ref("base.ou20_report_template")
        extension = view.inherit_children_ids
        self.assertEqual(len(extension), 1)
        for record in view | extension:
            self.assertNotIn("t-esc", record.arch_db)
            self.assertIn("t-out", record.arch_db)

    def test_currency_rate_unique_per_day(self):
        """
        Test that of two rates without company for the same currency and day, the
        last written one stays
        """
        rates = self.env["res.currency.rate"].search(
            [
                ("currency_id", "=", self.env.ref("base.CHF").id),
                ("company_id", "=", False),
                ("name", "=", "2000-01-03"),
            ]
        )
        self.assertEqual(len(rates), 1)
        self.assertAlmostEqual(rates.rate, 1.2)

    def test_mail_server_certificates(self):
        """
        Test that certificate and key of a mail server are stored as plain content
        """
        server = self.env["ir.mail_server"].search([("name", "=", "OU20 mail server")])
        self.assertEqual(
            server.smtp_ssl_certificate.content,
            b"-----BEGIN CERTIFICATE-----\nOU20\n-----END CERTIFICATE-----\n",
        )
        self.assertEqual(
            server.smtp_ssl_private_key.content,
            b"-----BEGIN PRIVATE KEY-----\nOU20\n-----END PRIVATE KEY-----\n",
        )

    def test_company_logo_web(self):
        """
        Test that the small logo of a company is stored where v20 reads it
        """
        company = self.env.ref("base.main_company")
        self.assertTrue(company.logo)
        attachment = self.env["ir.attachment"].search(
            [
                ("res_model", "=", "res.company"),
                ("res_field", "=", "logo_web"),
                ("res_id", "=", company.id),
            ]
        )
        self.assertEqual(len(attachment), 1)
        self.assertEqual(attachment.mimetype, "image/png")
