# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade


@openupgrade.migrate()
def migrate(env, version):
    # v20 splits the chart of accounts 'fr' into 'fr_comp' (companies) and
    # 'fr_asso' (associations); 'fr' is only their hidden parent. The v19 chart
    # is the one of companies. Without the change, loading the translations of
    # the charts fails for these companies.
    openupgrade.logged_query(
        env.cr,
        "UPDATE res_company SET chart_template = 'fr_comp' WHERE chart_template = 'fr'",
    )
