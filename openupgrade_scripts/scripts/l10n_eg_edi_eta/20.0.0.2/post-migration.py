# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import base64
import binascii
import json

from openupgradelib import openupgrade
from psycopg2 import sql


def res_company_api_mode(env):
    """'In Production Environment' becomes the sending mode"""
    if not openupgrade.column_exists(env.cr, "res_company", "l10n_eg_production_env"):
        return
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE res_company
        SET l10n_eg_edi_api_mode = CASE
            WHEN l10n_eg_production_env THEN 'production' ELSE 'preproduction' END
        WHERE l10n_eg_edi_api_mode IS NULL
            AND (
                l10n_eg_production_env
                OR NULLIF(TRIM(l10n_eg_client_identifier), '') IS NOT NULL
            )
        """,
    )


def invoicing_threshold(env):
    """
    The invoicing threshold moves from the company to a system parameter. Keep
    the v19 value if the companies agree on it; v19 companies without a value
    (0) get the v20 default.
    """
    cr = env.cr
    if not openupgrade.column_exists(cr, "res_company", "l10n_eg_invoicing_threshold"):
        return
    cr.execute(
        """
        SELECT DISTINCT l10n_eg_invoicing_threshold FROM res_company
        WHERE COALESCE(l10n_eg_invoicing_threshold, 0) != 0
        """
    )
    thresholds = [row[0] for row in cr.fetchall()]
    if len(thresholds) == 1:
        env["ir.config_parameter"].sudo().set_float(
            "l10n_eg_edi_eta.invoicing_threshold", thresholds[0]
        )
    elif thresholds:
        openupgrade.logger.warning(
            "Companies have different ETA invoicing thresholds %s; v20 has one "
            "for the database (system parameter l10n_eg_edi_eta.invoicing_threshold)",
            thresholds,
        )


def product_eta_code(env):
    """Set the v19 ETA code of each variant for every company it belongs to"""
    cr = env.cr
    legacy = openupgrade.get_legacy_name("l10n_eg_eta_code")
    if not openupgrade.column_exists(cr, "product_product", legacy):
        return
    openupgrade.logged_query(
        cr,
        sql.SQL(
            """
            UPDATE product_product product
            SET l10n_eg_eta_code = codes.value
            FROM (
                SELECT product.id,
                    jsonb_object_agg(company.id::varchar, product.{legacy}) AS value
                FROM product_product product
                JOIN product_template template
                    ON template.id = product.product_tmpl_id
                JOIN res_company company
                    ON template.company_id IS NULL OR company.id = template.company_id
                WHERE NULLIF(TRIM(product.{legacy}), '') IS NOT NULL
                GROUP BY product.id
            ) codes
            WHERE codes.id = product.id
            """
        ).format(legacy=sql.Identifier(legacy)),
    )


def _json_response(value):
    """The 'response' part of the JSON file v19 kept on the invoice"""
    if not value:
        return {}
    # v20 reads attachment fields as BinaryValue (raw content)
    content = value.content if hasattr(value, "content") else base64.b64decode(value)
    try:
        data = json.loads(content)
    except (binascii.Error, ValueError, TypeError):
        return {}
    response = data.get("response") if isinstance(data, dict) else None
    return response if isinstance(response, dict) else {}


def eta_submissions(env):
    """
    v19 kept the ETA answer on the invoice (uuid, submission number, JSON
    file) and the sending state in account.edi.document (format eg_eta). v20
    keeps it in l10n_eg_edi.eta.submission; without one, sent invoices are
    'to send' again. Create a submission for each invoice with an ETA uuid:
    cancelled if the EDI document was, rejected if ETA reported an error,
    else accepted (test outside production).
    """
    cr = env.cr
    if not openupgrade.column_exists(cr, "account_move", "l10n_eg_submission_number"):
        return
    edi_format = env.ref("l10n_eg_edi_eta.edi_eg_eta", raise_if_not_found=False)
    if edi_format and openupgrade.table_exists(cr, "account_edi_document"):
        cr.execute(
            """
            SELECT move_id, state, blocking_level FROM account_edi_document
            WHERE edi_format_id = %s
            """,
            (edi_format.id,),
        )
        edi_states = {row[0]: row[1:] for row in cr.fetchall()}
    else:
        edi_states = {}
    cr.execute(
        """
        SELECT move.id, move.l10n_eg_uuid, move.l10n_eg_submission_number,
            company.l10n_eg_edi_api_mode
        FROM account_move move
        JOIN res_company company ON company.id = move.company_id
        WHERE NULLIF(TRIM(move.l10n_eg_uuid), '') IS NOT NULL
            AND NOT EXISTS (
                SELECT 1 FROM l10n_eg_edi_eta_submission submission
                WHERE submission.move_id = move.id
            )
        ORDER BY move.id
        """
    )
    rows = cr.fetchall()
    moves = env["account.move"].browse([row[0] for row in rows])
    vals_list = []
    for (move_id, uuid, number, api_mode), move in zip(rows, moves, strict=True):
        edi_state, blocking_level = edi_states.get(move_id, (None, None))
        if edi_state == "cancelled":
            state = "cancel"
        elif edi_state == "to_send" and blocking_level == "error":
            # ETA found the document invalid (or cancelled it)
            state = "rejected"
        else:
            # v20 has no 'submitted, not yet validated' state either
            state = "accepted" if api_mode == "production" else "test"
        response = _json_response(move.l10n_eg_eta_json_doc_file)
        vals_list.append(
            {
                "move_id": move_id,
                "eta_document_uuid": uuid,
                "eta_document_longid": response.get("l10n_eg_long_id"),
                "eta_submission_id": number,
                "state": state,
            }
        )
    env["l10n_eg_edi.eta.submission"].create(vals_list)
    if edi_format and openupgrade.table_exists(cr, "account_edi_document"):
        # v20 drops the format; its EDI documents are kept in the submissions
        openupgrade.logged_query(
            cr,
            "DELETE FROM account_edi_document WHERE edi_format_id = %s",
            (edi_format.id,),
        )


@openupgrade.migrate()
def migrate(env, version):
    res_company_api_mode(env)
    invoicing_threshold(env)
    product_eta_code(env)
    eta_submissions(env)
