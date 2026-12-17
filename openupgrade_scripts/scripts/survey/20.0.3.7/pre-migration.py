# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade

# v20 colors the certificates with the company colors instead of fixed palettes:
# each v19 design keeps its look in the company colors
_layouts = {
    "modern_company": ("modern_purple", "modern_blue", "modern_gold"),
    "classic-1_company": ("classic_purple", "classic_blue", "classic_gold"),
}


@openupgrade.migrate()
def migrate(env, version):
    for new, old in _layouts.items():
        openupgrade.logged_query(
            env.cr,
            """
            UPDATE survey_survey SET certification_report_layout=%s
            WHERE certification_report_layout IN %s
            """,
            (new, old),
        )
