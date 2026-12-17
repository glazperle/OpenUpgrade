import json

from odoo import fields
from odoo.tests.common import TransactionCase
from odoo.tools import SQL
from odoo.tools.misc import mute_logger

from odoo.addons.base.models.ir_model import MODULE_UNINSTALL_FLAG


class TestOpenupgradeFramework(TransactionCase):
    def test_01_delete_undeletable_record(self):
        """
        Test that Odoo doesn't crash when deleting records that can't be deleted
        during module upgrade
        """
        with (
            mute_logger("odoo.sql_db"),
            self.assertLogs(
                "odoo.addons.openupgrade_framework.odoo_patch.odoo.orm.models"
            ),
        ):
            self.env.ref("base.partner_admin").with_context(
                **{MODULE_UNINSTALL_FLAG: True}
            ).unlink()

    def test_02_invalid_view(self):
        """
        Test that we patch away fatal view errors and log the problem
        """
        base_view = self.env["ir.ui.view"].create(
            {
                "model": "res.partner",
                "arch": '<form><field name="nonexisting_field" /></form>',
            }
        )
        inherited_view1 = self.env["ir.ui.view"].create(
            {
                "model": "res.partner",
                "inherit_id": base_view.id,
                "arch": '<field name="nonexisting_field2" position="replace" />',
            }
        )
        inherited_view2 = inherited_view1.copy()
        with self.assertLogs(
            "odoo.addons.openupgrade_framework.odoo_patch.odoo.addons.base.models.ir_ui_view",
        ):
            (inherited_view1 + inherited_view2)._get_combined_archs()

    def test_03_update_list(self):
        """
        Test that updating the module list marks uninstalled auto_install modules as
        to install if it's not a localization or country specific with a country not
        in use
        """
        IrModuleModule = self.env["ir.module.module"]
        self.env.company.country_id = self.env.ref("base.be")
        base = IrModuleModule.create(
            {
                "name": "openupgrade_framework_test_base",
                "state": "installed",
            }
        )
        auto_install = IrModuleModule.create(
            {
                "name": "openupgrade_framework_test_auto_install",
                "state": "uninstalled",
                "auto_install": "true",
                "dependencies_id": [
                    fields.Command.create({"name": base.name}),
                ],
            }
        )
        auto_install_country_specific = IrModuleModule.create(
            {
                "name": "l10n_openupgrade_framework_auto_install_country_specific",
                "state": "uninstalled",
                "auto_install": "true",
                "dependencies_id": [
                    fields.Command.create({"name": base.name}),
                ],
                "country_ids": [fields.Command.link(self.env.company.country_id.id)],
            }
        )
        unused_countries = (
            self.env["res.country"].search([])
            - self.env["res.company"].search([]).country_id
        )
        auto_install_country_specific2 = IrModuleModule.create(
            {
                "name": "l10n_openupgrade_framework_auto_install_country_specific2",
                "state": "uninstalled",
                "auto_install": "true",
                "dependencies_id": [
                    fields.Command.create({"name": base.name}),
                ],
                "country_ids": [fields.Command.link(unused_countries[:1].id)],
            }
        )
        auto_install_with_trigger_dependency = IrModuleModule.create(
            {
                "name": "openupgrade_framework_auto_install_with_trigger_dependency",
                "state": "uninstalled",
                "dependencies_id": [
                    fields.Command.create({"name": base.name}),
                ],
            }
        )
        auto_install_with_trigger = IrModuleModule.create(
            {
                "name": "openupgrade_framework_auto_install_with_trigger",
                "state": "uninstalled",
                "auto_install": "true",
                "dependencies_id": [
                    fields.Command.create({"name": base.name}),
                    fields.Command.create(
                        {
                            "name": auto_install_with_trigger_dependency.name,
                            "auto_install_required": False,
                        }
                    ),
                ],
            }
        )
        with mute_logger("odoo.modules.module"):
            self.env["ir.module.module"].update_list()
        self.assertEqual(auto_install.state, "to install")
        self.assertEqual(auto_install_country_specific.state, "to install")
        self.assertEqual(auto_install_country_specific2.state, "uninstalled")
        self.assertEqual(auto_install_with_trigger.state, "to install")
        self.assertEqual(auto_install_with_trigger_dependency.state, "to install")

    def test_04_validate_custom_views(self):
        """
        Test that invalid custom views cause a log entry in _validate_custom_views
        """
        IrUiView = self.env["ir.ui.view"]
        view1 = IrUiView.create(
            {
                "model": "res.partner",
                "arch": '<form><field name="invalid1" /></form>',
            }
        )
        view2 = IrUiView.create(
            {
                "model": "res.partner",
                "type": "form",
                "arch": "<form/>",
            }
        )
        # inject invalid xml to provoke an exception not already squelched by
        # _raise_view_error
        self.env.cr.execute(
            SQL(
                "UPDATE ir_ui_view SET arch_db=%s WHERE id=%s",
                json.dumps({"en_US": "<invalid xml"}),
                view2.id,
            )
        )
        view2.invalidate_recordset(["arch", "arch_db"])
        with self.assertLogs(
            "odoo.addons.openupgrade_framework.odoo_patch.odoo.addons.base.models.ir_ui_view",
        ) as logs:
            IrUiView._validate_custom_views("res.partner")
        self.assertTrue(
            any(
                f"view {view1.id} for model res.partner" in output
                for output in logs.output
            )
        )
        self.assertTrue(
            any(
                f"view {view2.id} for model res.partner" in output
                for output in logs.output
            )
        )

    def _unlink_obsolete(self, record):
        """Delete like ir.model.data#_process_end, return the warnings of the patch"""
        with (
            self.assertNoLogs("odoo.sql_db", level="ERROR"),
            # a deletion logs on INFO (odoo.models.unlink)
            self.assertLogs("odoo", level="INFO") as logs,
        ):
            # _process_end runs with the flag on ir.model.data and the records
            self.env["ir.model.data"].with_context(
                **{MODULE_UNINSTALL_FLAG: True}
            )._process_end_unlink_record(
                record.with_context(
                    **{MODULE_UNINSTALL_FLAG: True},
                    module="openupgrade_framework_test",
                )
            )
        return [
            line
            for line in logs.output
            if line.startswith("WARNING:odoo.addons.openupgrade_framework.")
        ]

    def _xmlid(self, record):
        return self.env["ir.model.data"].create(
            {
                "module": "openupgrade_framework_test",
                "name": f"{record._table}_{record.id}",
                "model": record._name,
                "res_id": record.id,
            }
        )

    def test_05_keep_referenced_obsolete_record(self):
        """
        Test that obsolete records that other data still points to are kept without
        sending the DELETE, also through ON DELETE CASCADE, and that their external
        ids become noupdate
        """
        cr = self.env.cr
        cr.execute(
            """
            CREATE TABLE openupgrade_test_child (
                id serial PRIMARY KEY,
                partner_id int REFERENCES res_partner(id) ON DELETE CASCADE,
                parent_id int REFERENCES openupgrade_test_child(id) ON DELETE RESTRICT
            );
            CREATE TABLE openupgrade_test_restrict (
                id serial PRIMARY KEY,
                partner_id int REFERENCES res_partner(id) ON DELETE RESTRICT,
                child_id int REFERENCES openupgrade_test_child(id) ON DELETE RESTRICT
            )
            """
        )
        partners = self.env["res.partner"].create(
            [{"name": name} for name in ("Restricted", "Cascaded", "Free")]
        )
        restricted, cascaded, free = partners
        data = self.env["ir.model.data"]
        for partner in partners:
            data += self._xmlid(partner)
        cr.execute(
            """
            INSERT INTO openupgrade_test_restrict (partner_id) VALUES (%(restricted)s);
            INSERT INTO openupgrade_test_child (partner_id) VALUES (%(cascaded)s);
            INSERT INTO openupgrade_test_restrict (child_id)
                SELECT id FROM openupgrade_test_child WHERE partner_id = %(cascaded)s;
            INSERT INTO openupgrade_test_child (partner_id) VALUES (%(free)s);
            INSERT INTO openupgrade_test_child (partner_id, parent_id)
                SELECT partner_id, id FROM openupgrade_test_child
                WHERE partner_id = %(free)s
            """,
            {"restricted": restricted.id, "cascaded": cascaded.id, "free": free.id},
        )
        warnings = self._unlink_obsolete(restricted)
        self.assertEqual(len(warnings), 1)
        self.assertIn("it is used by openupgrade_test_restrict.partner_id", warnings[0])
        warnings = self._unlink_obsolete(cascaded)
        self.assertEqual(len(warnings), 1)
        self.assertIn(
            "it is used by openupgrade_test_restrict.child_id "
            "(through openupgrade_test_child.partner_id)",
            warnings[0],
        )
        # rows the cascade deletes as well don't keep each other
        self.assertFalse(self._unlink_obsolete(free))
        self.assertEqual(partners.exists(), restricted + cascaded)
        self.assertEqual(data.exists(), data[:2])
        self.assertTrue(all(data[:2].mapped("noupdate")))
        cr.execute(
            "SELECT count(*) FROM openupgrade_test_child WHERE partner_id = %s",
            (free.id,),
        )
        self.assertEqual(cr.fetchone()[0], 0)

    def test_06_unlink_override_and_rollback(self):
        """
        Test that references an unlink override clears before the deletion don't
        keep the record, and that the changes of the override are undone when the
        record stays
        """
        menus = self.env["ir.ui.menu"].create(
            [{"name": "Obsolete parent"}, {"name": "Kept parent"}]
        )
        obsolete, kept = menus
        obsolete_child, kept_child = self.env["ir.ui.menu"].create(
            [
                {"name": "Child", "parent_id": obsolete.id},
                {"name": "Child", "parent_id": kept.id},
            ]
        )
        data = self._xmlid(obsolete) + self._xmlid(kept)
        self.env.cr.execute(
            """
            CREATE TABLE openupgrade_test_restrict (
                id serial PRIMARY KEY,
                menu_id int REFERENCES ir_ui_menu(id) ON DELETE RESTRICT
            );
            INSERT INTO openupgrade_test_restrict (menu_id) VALUES (%s)
            """,
            (kept.id,),
        )
        # ir.ui.menu#unlink detaches the children (parent_id ON DELETE RESTRICT)
        self.assertFalse(self._unlink_obsolete(obsolete))
        self.assertFalse(obsolete.exists())
        self.assertFalse(obsolete_child.parent_id)
        warnings = self._unlink_obsolete(kept)
        self.assertEqual(len(warnings), 1)
        self.assertIn("it is used by openupgrade_test_restrict.menu_id", warnings[0])
        self.env.invalidate_all()
        self.assertTrue(kept.exists())
        self.assertEqual(kept_child.parent_id, kept)
        self.assertEqual(data.exists(), data[1])
        self.assertTrue(data[1].noupdate)
