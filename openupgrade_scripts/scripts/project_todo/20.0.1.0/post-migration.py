# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade


@openupgrade.migrate()
def migrate(env, version):
    openupgrade.load_data(env, "project_todo", "20.0.1.0/noupdate_changes.xml")
    # load_data only writes en_US: drop the outdated translations of the changed
    # template, so that the v20 translations are loaded
    openupgrade.delete_record_translations(
        env.cr, "project_todo", ["todo_user_onboarding"], ["arch_db"]
    )
