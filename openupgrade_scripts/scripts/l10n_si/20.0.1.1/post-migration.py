# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade

# Tax tags that the v19 tax templates put on the intra-community taxes; v20
# drops them from data and templates
_tags = [
    "account_account_tag_l10n_si_rp_A3",
    "account_account_tag_l10n_si_rp_A4",
    "account_account_tag_l10n_si_rp_A5",
    "account_account_tag_l10n_si_rp_A6",
    "account_account_tag_l10n_si_rp_A7",
]


def obsolete_tags(env):
    """
    Take the tags off the taxes like a v20 chart has them. Odoo deletes them at
    the end of the update; a tag on journal items or accounts cannot be deleted
    (foreign key): archive it and keep its xmlid out of the cleanup instead.
    """
    cr = env.cr
    for name in _tags:
        tag = env.ref(f"l10n_si.{name}", raise_if_not_found=False)
        if not tag:
            continue
        openupgrade.logged_query(
            cr,
            """
            DELETE FROM account_account_tag_account_tax_repartition_line_rel
            WHERE account_account_tag_id = %s
            """,
            (tag.id,),
        )
        cr.execute(
            """
            SELECT 1 FROM account_account_tag_account_move_line_rel
            WHERE account_account_tag_id = %(tag)s
            UNION ALL
            SELECT 1 FROM account_account_account_tag
            WHERE account_account_tag_id = %(tag)s
            LIMIT 1
            """,
            {"tag": tag.id},
        )
        if cr.fetchone():
            cr.execute(
                "UPDATE account_account_tag SET active = FALSE WHERE id = %s",
                (tag.id,),
            )
            openupgrade.set_xml_ids_noupdate_value(env, "l10n_si", [name], True)
    env.invalidate_all()


@openupgrade.migrate()
def migrate(env, version):
    obsolete_tags(env)
