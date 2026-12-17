# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from markupsafe import Markup, escape
from openupgradelib import openupgrade


def maintenance_request_state(env):
    """
    v20 has a state instead of the archive flag, the done flag of the stage and the
    kanban state: cancelled (archived), done (done stage), changes requested
    (blocked), approved (ready for the next stage), in progress
    """
    openupgrade.add_columns(
        env,
        [("maintenance.request", "state", "selection", None, "maintenance_request")],
    )
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE maintenance_request mr
        SET state = CASE
            WHEN mr.archive THEN 'cancelled'
            WHEN (SELECT ms.done FROM maintenance_stage ms WHERE ms.id = mr.stage_id)
                THEN 'done'
            WHEN mr.kanban_state = 'blocked' THEN 'changes_requested'
            WHEN mr.kanban_state = 'done' THEN 'approved'
            ELSE 'normal'
        END
        WHERE mr.state IS NULL
        """,
    )


def maintenance_request_user_ids(env):
    """
    The technician is a list of users now. The relation table is created here, so
    that the ORM does not compute it from the equipment of the request
    """
    if openupgrade.table_exists(env.cr, "maintenance_request_res_users_rel"):
        return
    openupgrade.logged_query(
        env.cr,
        """
        CREATE TABLE maintenance_request_res_users_rel (
            maintenance_request_id INTEGER NOT NULL,
            res_users_id INTEGER NOT NULL,
            PRIMARY KEY (maintenance_request_id, res_users_id)
        );
        COMMENT ON TABLE maintenance_request_res_users_rel
            IS 'RELATION BETWEEN maintenance_request AND res_users';
        CREATE INDEX ON maintenance_request_res_users_rel (
            res_users_id, maintenance_request_id
        );
        INSERT INTO maintenance_request_res_users_rel (
            maintenance_request_id, res_users_id
        )
        SELECT mr.id, mr.user_id FROM maintenance_request mr
        JOIN res_users ru ON ru.id = mr.user_id;
        """,
    )


def maintenance_request_instructions(env):
    """
    Only text instructions are left: the link of a Google Slide goes into the text
    (as link only for http and https), the PDF becomes an ordinary attachment of the
    request
    """
    env.cr.execute(
        """
        SELECT id, instruction_google_slide, instruction_text
        FROM maintenance_request
        WHERE instruction_type = 'google_slide'
            AND COALESCE(instruction_google_slide, '') != ''
        """
    )
    for request_id, url, text in env.cr.fetchall():
        url = url.strip()
        if str(escape(url)) in (text or ""):
            continue
        if url.lower().startswith(("http://", "https://")):
            link = Markup('<p><a href="{url}" target="_blank">{url}</a></p>').format(
                url=url
            )
        else:
            # no link for other schemes (javascript:, data:, ...)
            link = Markup("<p>{url}</p>").format(url=url)
        env.cr.execute(
            "UPDATE maintenance_request SET instruction_text=%s WHERE id=%s",
            (str(Markup(text or "") + link), request_id),
        )
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE ir_attachment
        SET res_field = NULL,
            name = CASE WHEN name ILIKE '%.pdf' THEN name ELSE name || '.pdf' END
        WHERE res_model = 'maintenance.request' AND res_field = 'instruction_pdf'
        """,
    )


@openupgrade.migrate()
def migrate(env, version):
    maintenance_request_state(env)
    maintenance_request_user_ids(env)
    maintenance_request_instructions(env)
