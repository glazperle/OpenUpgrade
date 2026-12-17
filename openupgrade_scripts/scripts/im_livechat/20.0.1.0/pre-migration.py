# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade


def im_livechat_channel_member_history_operator(env):
    """
    v20 knows the agents and bots of a session only from the member history, the
    operator field is gone. Sessions of versions before 19.0 have no history: add a
    history line for their operator
    """
    openupgrade.logged_query(
        env.cr,
        """
        INSERT INTO im_livechat_channel_member_history (
            channel_id, partner_id, member_id, livechat_member_type,
            chatbot_script_id, create_uid, create_date, write_uid, write_date
        )
        SELECT
            dc.id, dc.livechat_operator_id, member.id,
            CASE WHEN script.id IS NULL THEN 'agent' ELSE 'bot' END,
            script.id, dc.create_uid, dc.create_date, dc.write_uid, dc.write_date
        FROM discuss_channel dc
        LEFT JOIN chatbot_script_step step ON step.id = dc.chatbot_current_step_id
        LEFT JOIN LATERAL (
            SELECT cs.id FROM chatbot_script cs
            WHERE cs.operator_partner_id = dc.livechat_operator_id
            ORDER BY (cs.id = step.chatbot_script_id) IS TRUE DESC, cs.id
            LIMIT 1
        ) script ON TRUE
        LEFT JOIN LATERAL (
            SELECT dcm.id FROM discuss_channel_member dcm
            WHERE dcm.channel_id = dc.id
                AND dcm.partner_id = dc.livechat_operator_id
                AND NOT EXISTS (
                    SELECT 1 FROM im_livechat_channel_member_history h
                    WHERE h.member_id = dcm.id
                )
            ORDER BY dcm.id
            LIMIT 1
        ) member ON TRUE
        WHERE dc.channel_type = 'livechat'
            AND dc.livechat_operator_id IS NOT NULL
            AND NOT EXISTS (
                SELECT 1 FROM im_livechat_channel_member_history h
                WHERE h.channel_id = dc.id AND h.partner_id = dc.livechat_operator_id
            )
        """,
    )


def im_livechat_channel_member_history_bot(env):
    """
    The chatbot of a session before 19.0 that forwarded it to a person is no longer
    the operator: add its history line from the current step of the session
    """
    openupgrade.logged_query(
        env.cr,
        """
        INSERT INTO im_livechat_channel_member_history (
            channel_id, partner_id, member_id, livechat_member_type,
            chatbot_script_id, create_uid, create_date, write_uid, write_date
        )
        SELECT
            dc.id, cs.operator_partner_id, member.id, 'bot', cs.id,
            dc.create_uid, dc.create_date, dc.write_uid, dc.write_date
        FROM discuss_channel dc
        JOIN chatbot_script_step step ON step.id = dc.chatbot_current_step_id
        JOIN chatbot_script cs ON cs.id = step.chatbot_script_id
        LEFT JOIN LATERAL (
            SELECT dcm.id FROM discuss_channel_member dcm
            WHERE dcm.channel_id = dc.id
                AND dcm.partner_id = cs.operator_partner_id
                AND NOT EXISTS (
                    SELECT 1 FROM im_livechat_channel_member_history h
                    WHERE h.member_id = dcm.id
                )
            ORDER BY dcm.id
            LIMIT 1
        ) member ON TRUE
        WHERE dc.channel_type = 'livechat'
            AND cs.operator_partner_id IS NOT NULL
            AND NOT EXISTS (
                SELECT 1 FROM im_livechat_channel_member_history h
                WHERE h.channel_id = dc.id AND h.partner_id = cs.operator_partner_id
            )
        """,
    )


def discuss_channel_livechat_rating(env):
    """
    The rating of a session is a selection on the session in v20: the last consumed
    rating, as rating_last_value of v19 (which is not always recomputed). 1, 3 or 5
    in live chats, other values by their rating text
    """
    openupgrade.add_columns(
        env,
        [("discuss.channel", "livechat_rating", "selection", None, "discuss_channel")],
    )
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE discuss_channel dc
        SET livechat_rating = CASE
            WHEN lr.rating >= 4 THEN '5'
            WHEN lr.rating >= 3 THEN '3'
            ELSE '1'
        END
        FROM (
            SELECT DISTINCT ON (res_id) res_id, rating
            FROM rating_rating
            WHERE res_model = 'discuss.channel' AND consumed
            ORDER BY res_id, write_date DESC, id DESC
        ) lr
        WHERE lr.res_id = dc.id
            AND lr.rating >= 1
            AND dc.channel_type = 'livechat'
            AND dc.livechat_rating IS NULL
        """,
    )


def discuss_channel_livechat_status(env):
    """
    'waiting' (for the customer) is gone, v19 set it back to 'in_progress' with the
    next message. The new 'looking for help since' starts with the last change of
    the session instead of the migration
    """
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE discuss_channel SET livechat_status = 'in_progress'
        WHERE livechat_status = 'waiting'
        """,
    )
    openupgrade.add_columns(
        env,
        [
            (
                "discuss.channel",
                "livechat_looking_for_help_since_dt",
                "datetime",
                None,
                "discuss_channel",
            )
        ],
    )
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE discuss_channel
        SET livechat_looking_for_help_since_dt =
            COALESCE(write_date, create_date, now() AT TIME ZONE 'UTC')
        WHERE livechat_status = 'need_help'
            AND livechat_looking_for_help_since_dt IS NULL
        """,
    )


@openupgrade.migrate()
def migrate(env, version):
    im_livechat_channel_member_history_operator(env)
    im_livechat_channel_member_history_bot(env)
    discuss_channel_livechat_rating(env)
    discuss_channel_livechat_status(env)
