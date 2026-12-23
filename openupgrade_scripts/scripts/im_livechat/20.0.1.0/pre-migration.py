# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import operator
import re

from openupgradelib import openupgrade

_rating_operators = {
    "=": operator.eq,
    "<": operator.lt,
    "<=": operator.le,
    ">": operator.gt,
    ">=": operator.ge,
}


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


def report_channel_filters(env):
    """
    im_livechat.report.channel#rating is a selection ('1', '3' or '5') instead of a
    number in v20, rating_text ('Unhappy', 'Neutral' or 'Happy') is gone and the
    average is measured by rating_percentage: change the saved filters
    """
    model = "im_livechat.report.channel"

    def new_leaf(match):
        quote, sign, value = match[1], match[3], float(match[4])
        if sign == "!=":
            values = [str(rating) for rating in (1, 3, 5) if rating == value]
        else:
            values = [
                str(rating)
                for rating in (1, 3, 5)
                if _rating_operators[sign](rating, value)
            ]
        new_sign = "not in" if sign == "!=" else "in"
        return f"{quote}rating{quote}, {quote}{new_sign}{quote}, {values}"

    pattern = re.compile(
        r"""(['"])rating\1\s*,\s*(['"])(=|!=|<=|>=|<|>)\2\s*,\s*(\d+(?:\.\d+)?)"""
    )
    env.cr.execute("SELECT id, domain FROM ir_filters WHERE model_id=%s", (model,))
    for filter_id, domain in env.cr.fetchall():
        new_domain = pattern.sub(new_leaf, domain or "")
        for old_value, new_value in (("Unhappy", 1), ("Neutral", 3), ("Happy", 5)):
            new_domain = re.sub(
                rf"""(['"]rating_text['"]\s*,[^\])]*)(['"]){old_value}\2""",
                rf"\g<1>\g<2>{new_value}\g<2>",
                new_domain,
            )
        if new_domain != (domain or ""):
            openupgrade.logged_query(
                env.cr,
                "UPDATE ir_filters SET domain=%s WHERE id=%s",
                (new_domain, filter_id),
            )
    for pattern in (
        r"""(['"]graph_measure['"]\s*:\s*['"])rating(['"])""",
        r"""(['"]pivot_measures['"]\s*:\s*\[[^]]*['"])rating(['"])""",
    ):
        openupgrade.logged_query(
            env.cr,
            """
            UPDATE ir_filters
            SET context=regexp_replace(
                context, %(pattern)s, '\\1rating_percentage\\2'
            )
            WHERE model_id=%(model)s AND context ~ %(pattern)s
            """,
            {"model": model, "pattern": pattern},
        )
    openupgrade.rename_field_references(env, [(model, "rating_text", "rating")])


@openupgrade.migrate()
def migrate(env, version):
    im_livechat_channel_member_history_operator(env)
    im_livechat_channel_member_history_bot(env)
    discuss_channel_livechat_rating(env)
    discuss_channel_livechat_status(env)
    report_channel_filters(env)
