# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade


def im_livechat_channel_member_history_recompute(env):
    """
    Agent and bot lists of the sessions whose history lines the pre-migration added
    """
    env.cr.execute(
        """
        SELECT h.id FROM im_livechat_channel_member_history h
        WHERE h.partner_id IS NOT NULL
            AND (
                h.livechat_member_type = 'agent' AND NOT EXISTS (
                    SELECT 1
                    FROM im_livechat_channel_member_history_discuss_channel_agent_rel r
                    WHERE r.discuss_channel_id = h.channel_id
                        AND r.res_partner_id = h.partner_id
                )
                OR h.livechat_member_type = 'bot' AND NOT EXISTS (
                    SELECT 1
                    FROM im_livechat_channel_member_history_discuss_channel_bot_rel r
                    WHERE r.discuss_channel_id = h.channel_id
                        AND r.res_partner_id = h.partner_id
                )
            )
        """
    )
    histories = env["im_livechat.channel.member.history"].browse(
        [row[0] for row in env.cr.fetchall()]
    )
    if histories:
        histories.modified(
            ["channel_id", "partner_id", "livechat_member_type", "chatbot_script_id"],
            create=True,
        )
        env.flush_all()


def im_livechat_channel_data_name(env):
    """The default channel is called 'Support' now, unless it was renamed"""
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE im_livechat_channel imc SET name = 'Support'
        FROM ir_model_data imd
        WHERE imd.module = 'im_livechat'
            AND imd.name = 'im_livechat_channel_data'
            AND imd.model = 'im_livechat.channel'
            AND imd.res_id = imc.id
            AND imc.name = 'YourWebsite.com'
        """,
    )


@openupgrade.migrate()
def migrate(env, version):
    im_livechat_channel_member_history_recompute(env)
    im_livechat_channel_data_name(env)
    openupgrade.load_data(
        env,
        "im_livechat",
        "20.0.1.0/noupdate_changes.xml",
        xml_transformation_filename="20.0.1.0/noupdate_changes-transformation.xml",
    )
