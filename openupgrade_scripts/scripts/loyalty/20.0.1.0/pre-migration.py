# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade


def loyalty_history_points_changed_date(env):
    """The date of a point movement is its creation date"""
    openupgrade.add_columns(
        env,
        [
            (
                "loyalty.history",
                "points_changed_date",
                "datetime",
                None,
                "loyalty_history",
            )
        ],
    )
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE loyalty_history
        SET points_changed_date = COALESCE(
            create_date, write_date, now() AT TIME ZONE 'UTC'
        )
        WHERE points_changed_date IS NULL
        """,
    )


def loyalty_history_issued_or_used(env):
    """
    A history line either awards or consumes points in v20, never both and never a
    negative amount. Negative amounts count on the other side, lines with both are
    split into an award line and a consumption line
    """
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE loyalty_history
        SET issued = GREATEST(COALESCE(issued, 0), 0)
                + GREATEST(-COALESCE(used, 0), 0),
            used = GREATEST(COALESCE(used, 0), 0)
                + GREATEST(-COALESCE(issued, 0), 0)
        WHERE issued IS NULL OR used IS NULL OR issued < 0 OR used < 0
        """,
    )
    openupgrade.logged_query(
        env.cr,
        """
        WITH both_sides AS (
            SELECT id FROM loyalty_history WHERE issued > 0 AND used > 0
        ), consumption AS (
            INSERT INTO loyalty_history (
                card_id, description, issued, used, order_model, order_id,
                points_changed_date, create_uid, create_date, write_uid, write_date
            )
            SELECT
                card_id, description, 0, used, order_model, order_id,
                points_changed_date, create_uid, create_date, write_uid, write_date
            FROM loyalty_history
            WHERE id IN (SELECT id FROM both_sides)
        )
        UPDATE loyalty_history SET used = 0
        WHERE id IN (SELECT id FROM both_sides)
        """,
    )


def loyalty_card_points(env):
    """
    The balance of a card is the sum of its history in v20, in v19 it was stored on
    the card. A line for the difference keeps the v19 balance
    """
    openupgrade.logged_query(
        env.cr,
        """
        INSERT INTO loyalty_history (
            card_id, description, issued, used, points_changed_date,
            create_uid, create_date, write_uid, write_date
        )
        SELECT
            lc.id,
            'Balance before the upgrade',
            GREATEST(COALESCE(lc.points, 0) - COALESCE(h.balance, 0), 0),
            GREATEST(COALESCE(h.balance, 0) - COALESCE(lc.points, 0), 0),
            COALESCE(lc.write_date, lc.create_date, now() AT TIME ZONE 'UTC'),
            lc.write_uid, now() AT TIME ZONE 'UTC',
            lc.write_uid, now() AT TIME ZONE 'UTC'
        FROM loyalty_card lc
        LEFT JOIN (
            SELECT card_id, SUM(issued) - SUM(used) AS balance
            FROM loyalty_history
            GROUP BY card_id
        ) h ON h.card_id = lc.id
        WHERE ABS(COALESCE(lc.points, 0) - COALESCE(h.balance, 0)) >= 0.005
        """,
    )


@openupgrade.migrate()
def migrate(env, version):
    loyalty_history_points_changed_date(env)
    loyalty_history_issued_or_used(env)
    loyalty_card_points(env)
