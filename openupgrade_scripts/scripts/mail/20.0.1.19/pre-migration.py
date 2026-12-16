# Copyright 2026 Hunki Enterprises BV
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade
from openupgradelib.openupgrade_merge_records import merge_records

_renamed_xmlids = [
    (
        "mail.action_view_mail_tracking_value",
        "mail_tracking.action_view_mail_tracking_value",
    ),
    ("mail.menu_mail_tracking_value", "mail_tracking.menu_mail_tracking_value"),
    (
        "mail.view_mail_tracking_value_form",
        "mail_tracking.view_mail_tracking_value_form",
    ),
    (
        "mail.view_mail_tracking_value_tree",
        "mail_tracking.view_mail_tracking_value_tree",
    ),
]

_renamed_tables = [
    ("mail_message_res_partner_starred_rel", "mail_message_res_partner_bookmarked_rel"),
]

_added_columns = [
    ("mail.activity", "phone", "char"),
    ("mail.activity", "role_id", "many2one"),
    ("mail.activity", "technical_usage", "selection", "none"),
    ("mail.activity.plan.template", "role_id", "many2one"),
]


def admin_channel_member_xmlid(env):
    """
    Create an xmlid for admin's channel member in the admin channel
    """
    env.cr.execute(
        """
        SELECT id
        FROM discuss_channel_member
        WHERE
        partner_id = (
            SELECT res_id FROM ir_model_data
            WHERE module='base' and name='partner_admin'
        )
        AND channel_id = (
            SELECT res_id FROM ir_model_data
            WHERE module='mail' and name='channel_admin'
        )
        AND NOT EXISTS (
            SELECT id FROM ir_model_data
            WHERE
            module='mail'
            AND name='channel_member_channel_admin_partner_admin'
        )
        """
    )
    for (_id,) in env.cr.fetchall():
        openupgrade.add_xmlid(
            env.cr,
            "mail",
            "channel_member_channel_admin_partner_admin",
            "discuss.channel.member",
            _id,
        )


def mail_message_message_type_tracking(env):
    """
    Set message_type=tracking for mail.message records with mail.tracking.value records
    Install mail_tracking if the query hit any records
    """
    count = openupgrade.logged_query(
        env.cr,
        """
        UPDATE
            mail_message
        SET
            message_type='tracking'
        FROM (
            SELECT DISTINCT mail_message_id FROM mail_tracking_value
        ) mail_message_value_distinct
        WHERE
            mail_message.id=mail_message_value_distinct.mail_message_id
        """,
    )
    if count:
        env["ir.module.module"].search(
            [("name", "=", "mail_tracking")]
        ).button_install()


def discuss_channel_member_indices(env):
    """
    Precompute discuss.channel#member_indices for chats like v20's
    _compute_member_indices does: sorted partner ids prefixed with p, then sorted
    guest ids prefixed with g, joined by commas.

    v20 adds a unique index on member_indices for chats and a check that chats have
    non-empty member_indices. v19 did not prevent duplicate chats, and chats lose
    their members when partners or guests are deleted, so before filling the column:

    - chats without any member become groups, which keeps their messages but
      needs no member combination
    - chats with one member left that have messages of someone else (the other
      member was deleted) become groups as well: their combination would be the one
      of the remaining member's chat with themself
    - chats with the same member combination are merged into the one with the most
      messages (lowest id on a tie), see discuss_channel_merge_duplicate_chats
    """
    cr = env.cr
    if not openupgrade.column_exists(cr, "discuss_channel", "member_indices"):
        openupgrade.logged_query(
            cr, "ALTER TABLE discuss_channel ADD COLUMN member_indices VARCHAR"
        )
    openupgrade.logged_query(
        cr,
        """
        UPDATE discuss_channel
        SET channel_type='group'
        WHERE channel_type='chat'
        AND member_indices IS NULL
        AND NOT EXISTS (
            SELECT 1 FROM discuss_channel_member
            WHERE discuss_channel_member.channel_id=discuss_channel.id
        )
        """,
    )
    openupgrade.logged_query(
        cr,
        """
        UPDATE discuss_channel
        SET channel_type='group'
        FROM (
            SELECT channel_id, min(partner_id) AS partner_id, min(guest_id) AS guest_id
            FROM discuss_channel_member
            GROUP BY channel_id
            HAVING count(*)=1
        ) sole_member
        WHERE discuss_channel.channel_type='chat'
        AND discuss_channel.member_indices IS NULL
        AND sole_member.channel_id=discuss_channel.id
        AND EXISTS (
            SELECT 1 FROM mail_message
            WHERE mail_message.model='discuss.channel'
            AND mail_message.res_id=discuss_channel.id
            AND mail_message.message_type='comment'
            AND NOT (
                mail_message.author_id IS NOT NULL
                AND mail_message.author_id=sole_member.partner_id
                OR mail_message.author_guest_id IS NOT NULL
                AND mail_message.author_guest_id=sole_member.guest_id
            )
        )
        """,
    )
    openupgrade.logged_query(
        cr,
        """
        UPDATE discuss_channel
        SET member_indices=array_to_string(
            ARRAY(
                SELECT 'p' || partner_id
                FROM discuss_channel_member
                WHERE channel_id=discuss_channel.id AND partner_id IS NOT NULL
                GROUP BY partner_id
                ORDER BY partner_id
            ) || ARRAY(
                SELECT 'g' || guest_id
                FROM discuss_channel_member
                WHERE channel_id=discuss_channel.id AND guest_id IS NOT NULL
                GROUP BY guest_id
                ORDER BY guest_id
            ),
            ','
        )
        WHERE channel_type='chat' AND member_indices IS NULL
        """,
    )
    discuss_channel_merge_duplicate_chats(env)


def discuss_channel_merge_duplicate_chats(env):
    """
    Merge chats with identical member_indices. The chat with the most messages
    survives, messages, attachments, followers and other references move there, the
    surviving members keep the latest read state of their duplicates.

    Chats that lost a member and have messages of the lost member are groups by now
    and not merged.
    """
    cr = env.cr
    cr.execute(
        """
        SELECT
            member_indices,
            array_agg(
                id
                ORDER BY (
                    SELECT count(*) FROM mail_message
                    WHERE model='discuss.channel' AND res_id=discuss_channel.id
                ) DESC, id
            )
        FROM discuss_channel
        WHERE channel_type='chat'
        GROUP BY member_indices
        HAVING count(*) > 1
        """
    )
    duplicates = cr.fetchall()
    if not duplicates:
        return
    openupgrade.message(
        cr,
        "mail",
        "discuss_channel",
        "member_indices",
        "Merging %s duplicate chats into %s chats",
        sum(len(ids) - 1 for _key, ids in duplicates),
        len(duplicates),
    )
    for _key, (target_id, *duplicate_ids) in duplicates:
        openupgrade.logged_query(
            cr,
            """
            UPDATE discuss_channel_member target
            SET
                seen_message_id=GREATEST(
                    target.seen_message_id, merged.seen_message_id
                ),
                fetched_message_id=GREATEST(
                    target.fetched_message_id, merged.fetched_message_id
                ),
                new_message_separator=GREATEST(
                    target.new_message_separator, merged.new_message_separator
                ),
                last_interest_dt=GREATEST(
                    target.last_interest_dt, merged.last_interest_dt
                ),
                last_seen_dt=GREATEST(target.last_seen_dt, merged.last_seen_dt),
                unpin_dt=CASE
                    WHEN target.unpin_dt IS NULL OR merged.pinned THEN NULL
                    ELSE GREATEST(target.unpin_dt, merged.unpin_dt)
                END
            FROM (
                SELECT
                    partner_id,
                    guest_id,
                    max(seen_message_id) seen_message_id,
                    max(fetched_message_id) fetched_message_id,
                    max(new_message_separator) new_message_separator,
                    max(last_interest_dt) last_interest_dt,
                    max(last_seen_dt) last_seen_dt,
                    max(unpin_dt) unpin_dt,
                    bool_or(unpin_dt IS NULL) pinned
                FROM discuss_channel_member
                WHERE channel_id IN %(duplicate_ids)s
                GROUP BY partner_id, guest_id
            ) merged
            WHERE
                target.channel_id=%(target_id)s
            AND target.partner_id IS NOT DISTINCT FROM merged.partner_id
            AND target.guest_id IS NOT DISTINCT FROM merged.guest_id
            """,
            {"target_id": target_id, "duplicate_ids": tuple(duplicate_ids)},
        )
        openupgrade.logged_query(
            cr,
            """
            UPDATE discuss_channel target
            SET last_interest_dt=GREATEST(
                target.last_interest_dt,
                (
                    SELECT max(last_interest_dt) FROM discuss_channel
                    WHERE id IN %(duplicate_ids)s
                )
            )
            WHERE target.id=%(target_id)s
            """,
            {"target_id": target_id, "duplicate_ids": tuple(duplicate_ids)},
        )
        # the members of the duplicates are the same as the target's and would
        # violate the unique indexes on members when moved; binary field attachments
        # (avatars) belong to the duplicate's fields and must not end up on the target
        openupgrade.logged_query(
            cr,
            """
            DELETE FROM ir_model_data
            WHERE model='discuss.channel.member' AND res_id IN (
                SELECT id FROM discuss_channel_member
                WHERE channel_id IN %(duplicate_ids)s
            )
            """,
            {"duplicate_ids": tuple(duplicate_ids)},
        )
        openupgrade.logged_query(
            cr,
            "DELETE FROM discuss_channel_member WHERE channel_id IN %(duplicate_ids)s",
            {"duplicate_ids": tuple(duplicate_ids)},
        )
        openupgrade.logged_query(
            cr,
            """
            DELETE FROM ir_attachment
            WHERE res_model='discuss.channel'
            AND res_id IN %(duplicate_ids)s
            AND res_field IS NOT NULL
            """,
            {"duplicate_ids": tuple(duplicate_ids)},
        )
        # merge_records looks up many2one_reference fields in ir_model_fields, which
        # has this information only for v20 models loaded already. Before mail is
        # loaded, the hardcoded list for v19 is the complete one
        version_info_org = openupgrade.version_info
        openupgrade.version_info = (19,)
        try:
            merge_records(
                env,
                "discuss.channel",
                duplicate_ids,
                target_id,
                method="sql",
                model_table="discuss_channel",
            )
        finally:
            openupgrade.version_info = version_info_org


@openupgrade.migrate()
def migrate(env, version):
    openupgrade.rename_xmlids(env.cr, _renamed_xmlids)
    if openupgrade.table_exists(env.cr, _renamed_tables[0][0]):
        openupgrade.rename_tables(env.cr, _renamed_tables)
    openupgrade.add_columns(env, _added_columns)
    admin_channel_member_xmlid(env)
    mail_message_message_type_tracking(env)
    discuss_channel_member_indices(env)
