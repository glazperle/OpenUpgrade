# Copyright 2026 KH1688
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade

# field of a report without table: only the export templates
_renamed_field_references = [
    ("hr.leave.attendance.report", "leave_type_names", "work_entry_type_names"),
]


@openupgrade.migrate()
def migrate(env, version):
    openupgrade.rename_field_references(env, _renamed_field_references)
