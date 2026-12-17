# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade


def website_rewrite_required(env):
    """
    url_from and redirect_type are required in v20. A v19 rewrite without
    them never matched a request: delete it, it cannot get the NOT NULL
    constraint otherwise.
    """
    openupgrade.logged_query(
        env.cr,
        """
        DELETE FROM website_rewrite
        WHERE COALESCE(url_from, '') = '' OR redirect_type IS NULL
        """,
    )


def ir_ui_view_visibility(env):
    """
    The public visibility of v19 ('' or empty) is 'public' in v20, and the
    field is required.
    """
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE ir_ui_view SET visibility = 'public'
        WHERE visibility IS NULL OR visibility = ''
        """,
    )


@openupgrade.migrate()
def migrate(env, version):
    ir_ui_view_visibility(env)
    website_rewrite_required(env)
    openupgrade.cow_templates_mark_if_equal_to_upstream(env.cr)
