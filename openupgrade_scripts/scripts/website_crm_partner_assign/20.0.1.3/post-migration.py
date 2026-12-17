# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade


def res_partner_grade_published_date(env):
    """
    published_date of the grades is new, from website_partnership, a new
    dependency, which has no migration scripts as it is installed: published
    grades get their creation date, the best date v19 kept, as for the other
    published records. Unpublished ones stay empty.
    """
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE res_partner_grade SET published_date = create_date
        WHERE is_published AND published_date IS NULL
        """,
    )


@openupgrade.migrate()
def migrate(env, version):
    res_partner_grade_published_date(env)
