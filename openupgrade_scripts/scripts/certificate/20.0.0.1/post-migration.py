# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade


@openupgrade.migrate()
def migrate(env, version):
    # v19 adds the missing CA certificates of an uploaded chain already, as
    # '<common name or serial number> (CA)' without private key; v20 marks them
    # with the new scope 'ca'
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE certificate_certificate SET scope = 'ca'
        WHERE scope IS NULL
            AND private_key_id IS NULL
            AND name IN (
                subject_common_name || ' (CA)', serial_number || ' (CA)'
            )
        """,
    )
