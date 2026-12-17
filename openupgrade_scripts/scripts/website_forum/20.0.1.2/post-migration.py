# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade
from psycopg2 import sql


def forum_post_comment(env):
    """
    forum.post is no mail.thread anymore: comments are forum.post.comment
    records. v19 showed as comments the messages of type comment, email and
    email_outgoing of a post (website_message_ids), with their creator as
    author. They become comments with the same creator and dates, and the
    messages are removed. Internal notes were not shown and stay messages.
    """
    cr = env.cr
    cr.execute(
        """
        CREATE TEMP TABLE ou_forum_post_comment ON COMMIT DROP AS
        SELECT mm.id
        FROM mail_message mm
        JOIN forum_post fp ON fp.id = mm.res_id
        LEFT JOIN mail_message_subtype mms ON mms.id = mm.subtype_id
        WHERE mm.model = 'forum.post'
            AND mm.message_type IN ('comment', 'email', 'email_outgoing')
            AND NOT COALESCE(mm.is_internal, FALSE)
            AND NOT COALESCE(mms.internal, FALSE)
        """
    )
    openupgrade.logged_query(
        cr,
        """
        INSERT INTO forum_post_comment
            (post_id, body, create_uid, create_date, write_uid, write_date)
        SELECT mm.res_id, mm.body, mm.create_uid, mm.create_date,
            mm.write_uid, mm.write_date
        FROM mail_message mm
        JOIN ou_forum_post_comment c ON c.id = mm.id
        ORDER BY mm.create_date, mm.id
        """,
    )
    openupgrade.logged_query(
        cr,
        "DELETE FROM mail_message WHERE id IN (SELECT id FROM ou_forum_post_comment)",
    )
    cr.execute("DROP TABLE ou_forum_post_comment")


def forum_followers(env):
    """
    Posts and tags are no mail.thread anymore: their followers are the
    partners of follower_ids, without subtypes.
    """
    for model, table, relation, column in (
        ("forum.post", "forum_post", "forum_post_follower_rel", "forum_post_id"),
        ("forum.tag", "forum_tag", "forum_tag_follower_rel", "forum_tag_id"),
    ):
        openupgrade.logged_query(
            env.cr,
            sql.SQL(
                """
                INSERT INTO {relation} ({column}, res_partner_id)
                SELECT DISTINCT mf.res_id, mf.partner_id
                FROM mail_followers mf
                JOIN {table} t ON t.id = mf.res_id
                WHERE mf.res_model = %s AND mf.partner_id IS NOT NULL
                ON CONFLICT DO NOTHING
                """
            ).format(
                relation=sql.Identifier(relation),
                column=sql.Identifier(column),
                table=sql.Identifier(table),
            ),
            (model,),
        )
        openupgrade.logged_query(
            env.cr, "DELETE FROM mail_followers WHERE res_model = %s", (model,)
        )


@openupgrade.migrate()
def migrate(env, version):
    openupgrade.load_data(env, "website_forum", "20.0.1.2/noupdate_changes.xml")
    openupgrade.delete_record_translations(
        env.cr,
        "website_forum",
        [
            "forum_post_template_new_answer",
            "forum_post_template_new_question",
            "forum_post_template_validation",
        ],
        ["arch_db"],
    )
    forum_post_comment(env)
    forum_followers(env)
