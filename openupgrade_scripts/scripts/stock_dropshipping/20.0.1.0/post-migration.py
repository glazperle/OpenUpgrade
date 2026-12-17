# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade


def stock_lot_partner_ids(env):
    """
    stock.lot#partner_ids is a stored many2many in v20 (filled by stock for
    outgoing pickings). A dropship (from a vendor or a transit location without
    company to a customer or such a transit location) adds the dropship address
    of its purchase order, else the delivery address of its sale order, else the
    partner of the picking. Fill it from the done move lines of dropships, without
    partners of another company, as stock does. v20 takes the purchase order of
    the first move of the picking (related field); the purchase order of the
    move of the line is taken here, the same for pickings created from a
    purchase order.
    """
    openupgrade.logged_query(
        env.cr,
        """
        INSERT INTO res_partner_stock_lot_rel (stock_lot_id, res_partner_id)
        SELECT DISTINCT sml.lot_id, rp.id
        FROM stock_move_line sml
        JOIN stock_move sm ON sm.id = sml.move_id
        JOIN stock_picking sp ON sp.id = sm.picking_id
        JOIN stock_location src ON src.id = sp.location_id
        JOIN stock_location dest ON dest.id = sp.location_dest_id
        JOIN stock_lot sl ON sl.id = sml.lot_id
        LEFT JOIN purchase_order_line pol ON pol.id = sm.purchase_line_id
        LEFT JOIN purchase_order po ON po.id = pol.order_id
        LEFT JOIN sale_order so ON so.id = sp.sale_id
        JOIN res_partner rp ON rp.id = COALESCE(
            po.dest_address_id, so.partner_shipping_id, sp.partner_id
        )
        WHERE sml.state = 'done'
        AND (src.usage = 'supplier'
            OR (src.usage = 'transit' AND src.company_id IS NULL))
        AND (dest.usage = 'customer'
            OR (dest.usage = 'transit' AND dest.company_id IS NULL))
        AND (rp.company_id IS NULL OR sl.company_id IS NULL
            OR rp.company_id = sl.company_id)
        ON CONFLICT DO NOTHING
        """,
    )


@openupgrade.migrate()
def migrate(env, version):
    stock_lot_partner_ids(env)
