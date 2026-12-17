# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade

_deleted_xmlids = [
    # v20 shows alternatives with the module purchase_alternative, which the
    # pre-migration installs
    "purchase_requisition.group_purchase_alternatives",
]


@openupgrade.migrate()
def migrate(env, version):
    openupgrade.delete_records_safely_by_xml_id(env, _deleted_xmlids)
