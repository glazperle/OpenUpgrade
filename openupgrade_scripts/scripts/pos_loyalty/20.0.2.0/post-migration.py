# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade


def pos_order_line_card_id_topup(env):
    """
    v20 links the lines selling a gift card or topping up an eWallet to the card
    (card_id), and debits the card when such a line is refunded. v19 only linked
    reward lines: link the lines of earlier orders where the card is certain, i.e.
    the order credited a single card of the program (history, or the card it
    created) and the line sells a product of the program
    """
    openupgrade.logged_query(
        env.cr,
        """
        WITH order_card AS (
            SELECT lh.order_id, lh.card_id
            FROM loyalty_history lh
            WHERE lh.order_model = 'pos.order' AND lh.issued > 0
            UNION
            SELECT lc.source_pos_order_id, lc.id
            FROM loyalty_card lc
            WHERE lc.source_pos_order_id IS NOT NULL
        ), single_card AS (
            SELECT oc.order_id, lc.program_id, MIN(lc.id) AS card_id
            FROM order_card oc
            JOIN loyalty_card lc ON lc.id = oc.card_id
            JOIN loyalty_program lp ON lp.id = lc.program_id
            WHERE lp.program_type IN ('gift_card', 'ewallet')
            GROUP BY oc.order_id, lc.program_id
            HAVING COUNT(DISTINCT lc.id) = 1
        )
        UPDATE pos_order_line pol
        SET card_id = sc.card_id
        FROM single_card sc
        WHERE sc.order_id = pol.order_id
        AND pol.card_id IS NULL
        AND NOT COALESCE(pol.is_reward_line, FALSE)
        AND pol.qty > 0
        AND EXISTS (
            SELECT 1
            FROM loyalty_rule lr
            JOIN loyalty_rule_product_product_rel rel ON rel.loyalty_rule_id = lr.id
            WHERE lr.program_id = sc.program_id
            AND rel.product_product_id = pol.product_id
        )
        """,
    )


@openupgrade.migrate()
def migrate(env, version):
    pos_order_line_card_id_topup(env)
