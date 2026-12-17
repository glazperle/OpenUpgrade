# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade


def pos_preset_delivery_from_address(env):
    """
    The new sender address of the presets is computed from the company address
    when it isn't set, but its coordinates are only located when the address
    fields are written. v20 measures the distance of delivery addresses from
    these coordinates as soon as the sender address is set: empty it for the
    existing presets, so that v20 doesn't measure from (0, 0)
    """
    env.flush_all()
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE pos_preset
        SET delivery_from_address=NULL
        WHERE delivery_from_address IS NOT NULL
            AND COALESCE(delivery_from_latitude, 0)=0
            AND COALESCE(delivery_from_longitude, 0)=0
        """,
    )
    env["pos.preset"].invalidate_model(["delivery_from_address"])


@openupgrade.migrate()
def migrate(env, version):
    pos_preset_delivery_from_address(env)
    openupgrade.load_data(env, "pos_self_order", "20.0.1.0/noupdate_changes.xml")
    openupgrade.delete_record_translations(
        env.cr,
        "pos_self_order",
        ["delivery_email_template", "takeout_email_template"],
        ["body_html", "description"],
    )
