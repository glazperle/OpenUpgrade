# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade
from psycopg2 import sql


def _losing_all_industries(env, relation, column, industry_ids):
    """Records of a many2many to industries whose industries are all deleted"""
    if not openupgrade.table_exists(env.cr, relation):
        return []
    env.cr.execute(
        sql.SQL(
            """
            SELECT {column} FROM {relation}
            GROUP BY {column}
            HAVING bool_and(crm_iap_lead_industry_id IN %s)
            """
        ).format(column=sql.Identifier(column), relation=sql.Identifier(relation)),
        (tuple(industry_ids),),
    )
    return [row[0] for row in env.cr.fetchall()]


def delete_obsolete_industries(env):
    """
    v20 mines by SIC major group (sic_group and division_id, both required).
    The v19 industries carry only identifiers of the old service and cannot be
    mapped; after the data is loaded, they are the industries without SIC
    group. Delete them now rather than at the end of the update, so that the new
    columns get their NOT NULL constraint.

    An empty industry filter matches every industry. Active reveal rules
    (website_crm_iap_reveal) that lose all their industries are archived, so
    that they do not create leads for any company; draft mining requests in the
    same case are reported.
    """
    cr = env.cr
    cr.execute("SELECT id FROM crm_iap_lead_industry WHERE sic_group IS NULL")
    industry_ids = [row[0] for row in cr.fetchall()]
    if not industry_ids:
        return
    rule_ids = _losing_all_industries(
        env,
        "crm_iap_lead_industry_crm_reveal_rule_rel",
        "crm_reveal_rule_id",
        industry_ids,
    )
    if rule_ids:
        openupgrade.logged_query(
            cr,
            "UPDATE crm_reveal_rule SET active = FALSE WHERE active AND id IN %s",
            (tuple(rule_ids),),
        )
        openupgrade.message(
            cr,
            "crm_iap_mine",
            "crm_reveal_rule",
            "industry_tag_ids",
            "Archived lead generation rules whose industries no longer exist "
            "(set SIC industries and reactivate them): %s",
            rule_ids,
        )
    request_ids = _losing_all_industries(
        env,
        "crm_iap_lead_industry_crm_iap_lead_mining_request_rel",
        "crm_iap_lead_mining_request_id",
        industry_ids,
    )
    if request_ids:
        cr.execute(
            "SELECT id FROM crm_iap_lead_mining_request "
            "WHERE state = 'draft' AND id IN %s",
            (tuple(request_ids),),
        )
        draft_ids = [row[0] for row in cr.fetchall()]
        if draft_ids:
            openupgrade.message(
                cr,
                "crm_iap_mine",
                "crm_iap_lead_mining_request",
                "industry_ids",
                "Draft lead mining requests lost their industries, they would mine "
                "every industry: %s",
                draft_ids,
            )
    industries = env["crm.iap.lead.industry"].browse(industry_ids)
    openupgrade.message(
        cr,
        "crm_iap_mine",
        "crm_iap_lead_industry",
        "sic_group",
        "Deleted industries without SIC group: %s",
        ", ".join(industries.mapped("name")),
    )
    industries.unlink()


@openupgrade.migrate()
def migrate(env, version):
    delete_obsolete_industries(env)
