# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade


def card_language(env):
    """
    v20 renders cards per language (card.card#lang, required) and a card mailing
    chooses the language of its cards (mailing.mailing#card_lang). v19 cards had no
    language: all cards and mailings of a campaign get the language of its
    responsible, else of its creator, else English or the first active language, so
    that the mailings keep finding their cards
    """
    cr = env.cr
    openupgrade.add_columns(
        env,
        [
            (model, field, "selection", None)
            for model, table, field in (
                ("card.card", "card_card", "lang"),
                ("mailing.mailing", "mailing_mailing", "card_lang"),
            )
            if not openupgrade.column_exists(cr, table, field)
        ],
    )
    openupgrade.logged_query(
        cr,
        """
        CREATE TEMPORARY TABLE ou_card_campaign_lang AS
        SELECT card_campaign.id, COALESCE(
            (
                SELECT res_partner.lang FROM res_users
                JOIN res_partner ON res_partner.id=res_users.partner_id
                JOIN res_lang ON res_lang.code=res_partner.lang AND res_lang.active
                WHERE res_users.id=card_campaign.user_id
            ),
            (
                SELECT res_partner.lang FROM res_users
                JOIN res_partner ON res_partner.id=res_users.partner_id
                JOIN res_lang ON res_lang.code=res_partner.lang AND res_lang.active
                WHERE res_users.id=card_campaign.create_uid
            ),
            (
                SELECT code FROM res_lang WHERE active
                ORDER BY code='en_US' DESC, id LIMIT 1
            )
        ) AS lang
        FROM card_campaign
        """,
    )
    openupgrade.logged_query(
        cr,
        """
        UPDATE card_card SET lang=ou_card_campaign_lang.lang
        FROM ou_card_campaign_lang
        WHERE ou_card_campaign_lang.id=card_card.campaign_id AND card_card.lang IS NULL
        """,
    )
    openupgrade.logged_query(
        cr,
        """
        UPDATE mailing_mailing SET card_lang=ou_card_campaign_lang.lang
        FROM ou_card_campaign_lang
        WHERE ou_card_campaign_lang.id=mailing_mailing.card_campaign_id
        AND mailing_mailing.card_lang IS NULL
        """,
    )
    cr.execute("DROP TABLE ou_card_campaign_lang")


def card_campaign_image_preview(env):
    """
    v19 stored binary fields without attachment as base64, v20 reads the plain
    content from the column (a plain image has bytes that base64 doesn't have)
    """
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE card_campaign
        SET image_preview=decode(encode(image_preview, 'escape'), 'base64')
        WHERE encode(image_preview, 'escape') ~ '^[A-Za-z0-9+/=[:space:]]+$'
        """,
    )


@openupgrade.migrate()
def migrate(env, version):
    card_language(env)
    card_campaign_image_preview(env)
