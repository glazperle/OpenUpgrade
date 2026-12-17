# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade


@openupgrade.migrate()
def migrate(env, version):
    # v20 finds the leads of a survey by their UTM reference
    if openupgrade.column_exists(env.cr, "crm_lead", "origin_survey_id"):
        openupgrade.logged_query(
            env.cr,
            """
            UPDATE crm_lead
            SET utm_reference='survey.survey,' || origin_survey_id
            WHERE origin_survey_id IS NOT NULL AND utm_reference IS NULL
            """,
        )
