# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import logging

from openupgradelib import openupgrade

_logger = logging.getLogger(__name__)


def chatbot_script_step_create_lead_and_forward(env):
    """
    'Create Lead & Forward' is gone: the step becomes 'Create Lead', followed by a new
    'Forward to Operator' step with the same conditions and expertise. The steps of
    these scripts are numbered again in their order, so that the forward step comes
    right after its lead step. Sessions that stopped at the old step (forwarded) stop
    at the forward step now, as v20 knows forwarded sessions by their step type.

    The message stays on the lead step: v19 posted it only when an operator was
    found, but v20 would post an empty lead step as a removed message
    """
    cr = env.cr
    cr.execute(
        """
        SELECT DISTINCT chatbot_script_id FROM chatbot_script_step
        WHERE step_type = 'create_lead_and_forward'
        """
    )
    for (script_id,) in cr.fetchall():
        cr.execute(
            """
            SELECT id, step_type FROM chatbot_script_step
            WHERE chatbot_script_id = %s
            ORDER BY sequence NULLS LAST, id
            """,
            (script_id,),
        )
        sequence = 0
        for step_id, step_type in cr.fetchall():
            sequence += 1
            cr.execute(
                "UPDATE chatbot_script_step SET sequence = %s WHERE id = %s",
                (sequence, step_id),
            )
            if step_type != "create_lead_and_forward":
                continue
            sequence += 1
            cr.execute(
                """
                INSERT INTO chatbot_script_step (
                    chatbot_script_id, sequence, step_type,
                    create_uid, create_date, write_uid, write_date
                )
                SELECT chatbot_script_id, %s, 'forward_operator',
                    create_uid, create_date, write_uid, write_date
                FROM chatbot_script_step WHERE id = %s
                RETURNING id
                """,
                (sequence, step_id),
            )
            forward_id = cr.fetchone()[0]
            cr.execute(
                """
                INSERT INTO chatbot_script_answer_chatbot_script_step_rel (
                    chatbot_script_step_id, chatbot_script_answer_id
                )
                SELECT %(forward)s, chatbot_script_answer_id
                FROM chatbot_script_answer_chatbot_script_step_rel
                WHERE chatbot_script_step_id = %(step)s;

                INSERT INTO chatbot_script_step_im_livechat_expertise_rel (
                    chatbot_script_step_id, im_livechat_expertise_id
                )
                SELECT %(forward)s, im_livechat_expertise_id
                FROM chatbot_script_step_im_livechat_expertise_rel
                WHERE chatbot_script_step_id = %(step)s;

                UPDATE discuss_channel SET chatbot_current_step_id = %(forward)s
                WHERE chatbot_current_step_id = %(step)s;

                UPDATE chatbot_script_step SET step_type = 'create_lead'
                WHERE id = %(step)s;
                """,
                {"forward": forward_id, "step": step_id},
            )
        _logger.info(
            "chatbot.script %s: 'Create Lead & Forward' split, steps renumbered",
            script_id,
        )


@openupgrade.migrate()
def migrate(env, version):
    chatbot_script_step_create_lead_and_forward(env)
