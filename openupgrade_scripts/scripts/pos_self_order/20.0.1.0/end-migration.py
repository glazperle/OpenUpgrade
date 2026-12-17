# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade


def pos_preset_sms_receipt_template(env):
    """
    pos_self_order_sms is new in v20 and installed during the migration; its data
    give the takeout and delivery presets of pos_restaurant the SMS receipt
    template, so that paid self orders with a phone number send a SMS even where
    the point of sale doesn't send SMS receipts. v19 sent none for self orders:
    the presets of the module data lose the template again.
    """
    if not openupgrade.column_exists(env.cr, "pos_preset", "sms_receipt_template_id"):
        return
    template = env.ref("pos_sms.sms_template_data_point_of_sale", False)
    presets = [
        env.ref(xmlid, False)
        for xmlid in (
            "pos_restaurant.pos_takeout_preset",
            "pos_restaurant.pos_delivery_preset",
        )
    ]
    preset_ids = [preset.id for preset in presets if preset]
    if not template or not preset_ids:
        return
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE pos_preset SET sms_receipt_template_id = NULL
        WHERE id IN %s AND sms_receipt_template_id = %s
        """,
        (tuple(preset_ids), template.id),
    )
    env["pos.preset"].invalidate_model(["sms_receipt_template_id"])


@openupgrade.migrate()
def migrate(env, version):
    pos_preset_sms_receipt_template(env)
