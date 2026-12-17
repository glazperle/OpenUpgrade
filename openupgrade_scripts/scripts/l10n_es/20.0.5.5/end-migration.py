# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade
from psycopg2 import sql

# v19 Canary chart -> v20 common chart, as in the pre-migration
_chart_templates = {
    "es_canary_assoc": "es_assec",
    "es_canary_full": "es_full",
    "es_canary_pymes": "es_pymes",
}


@openupgrade.migrate()
def migrate(env, version):
    # the pre-migration parked the Canary charts; Odoo's migration 5.5 has run
    legacy = openupgrade.get_legacy_name("chart_template")
    if not openupgrade.column_exists(env.cr, "res_company", legacy):
        return
    openupgrade.logged_query(
        env.cr,
        sql.SQL(
            """
            UPDATE res_company company
            SET chart_template = map.new
            FROM unnest(%s::varchar[], %s::varchar[]) AS map(old, new)
            WHERE company.{legacy} = map.old
                AND company.chart_template IS NULL
            """
        ).format(legacy=sql.Identifier(legacy)),
        (list(_chart_templates), list(_chart_templates.values())),
    )
