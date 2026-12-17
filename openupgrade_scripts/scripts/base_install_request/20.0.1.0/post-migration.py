# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade


@openupgrade.migrate()
def migrate(env, version):
    # v20 renders the installation request with a QWeb view instead
    openupgrade.delete_records_safely_by_xml_id(
        env, ["base_install_request.mail_template_base_install_request"]
    )
