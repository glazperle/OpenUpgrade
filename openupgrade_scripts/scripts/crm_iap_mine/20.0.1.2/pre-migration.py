# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import csv

from openupgradelib import openupgrade

from odoo.tools.misc import file_path

# v20 reuses these XML IDs for other industries (33 'Consumer Staples' becomes
# 'Primary Metal Industries', 86 'Media' becomes 'Membership Organizations')
_reused_xmlids = ["crm_iap_mine_industry_33", "crm_iap_mine_industry_86"]


def detach_reused_xmlids(env):
    """
    Keep the v20 data from overwriting a v19 industry with another one, which
    would silently change the criteria of mining requests and reveal rules.
    The v19 records lose their XML ID and are deleted in the post-migration.
    """
    openupgrade.logged_query(
        env.cr,
        """
        DELETE FROM ir_model_data
        WHERE module = 'crm_iap_mine'
            AND model = 'crm.iap.lead.industry'
            AND name IN %s
        """,
        (tuple(_reused_xmlids),),
    )


def match_industries_by_name(env):
    """
    The v20 data creates its industries under a unique name. An industry that
    has such a name already (the v19 'Real Estate', or one created by hand)
    takes the XML ID of the v20 industry, so that the data updates it instead of
    failing on the unique name, and requests and rules keep it.
    """
    cr = env.cr
    with open(
        file_path("crm_iap_mine/data/crm.iap.lead.industry.csv"), encoding="utf-8"
    ) as csv_file:
        v20_xmlids = {row["name"]: row["id"] for row in csv.DictReader(csv_file)}
    cr.execute(
        """
        SELECT ind.id, ind.name->>'en_US', imd.id
        FROM crm_iap_lead_industry ind
        LEFT JOIN ir_model_data imd ON imd.module = 'crm_iap_mine'
            AND imd.model = 'crm.iap.lead.industry'
            AND imd.res_id = ind.id
        ORDER BY ind.id
        """
    )
    for industry_id, name, data_id in cr.fetchall():
        xmlid = v20_xmlids.get(name)
        if not xmlid:
            continue
        cr.execute(
            "SELECT 1 FROM ir_model_data WHERE module = 'crm_iap_mine' AND name = %s",
            (xmlid,),
        )
        if cr.fetchone():
            continue
        if data_id:
            openupgrade.logged_query(
                cr,
                "UPDATE ir_model_data SET name = %s, noupdate = FALSE WHERE id = %s",
                (xmlid, data_id),
            )
        else:
            openupgrade.add_xmlid(
                cr, "crm_iap_mine", xmlid, "crm.iap.lead.industry", industry_id
            )


@openupgrade.migrate()
def migrate(env, version):
    detach_reused_xmlids(env)
    match_industries_by_name(env)
