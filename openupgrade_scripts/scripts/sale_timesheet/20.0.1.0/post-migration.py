# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade


@openupgrade.migrate()
def migrate(env, version):
    # The analytic line rules of account become ir.access records that account
    # creates active. sale_timesheet replaces them by its own rules (limited to
    # lines without project) and deactivates them in noupdate data, which an
    # update does not load. The same data links the timesheet report to the
    # invoice templates.
    openupgrade.load_data(env, "sale_timesheet", "20.0.1.0/noupdate_changes.xml")
