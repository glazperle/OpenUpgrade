# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade


@openupgrade.migrate()
def migrate(env, version):
    # the offboarding step of the fleet manager is gone with its responsible type
    openupgrade.delete_records_safely_by_xml_id(env, ["hr_fleet.offboarding_fleet"])
