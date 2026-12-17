# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade


@openupgrade.migrate()
def migrate(env, version):
    # l10n_dk_oioubl (merged into l10n_dk) offered OIOUBL 2.01, v20 only builds
    # OIOUBL 2.1 (key of the merged l10n_dk_nemhandel). The format is stored per
    # company in invoice_edi_format_store, its fallback in ir.default.
    if not openupgrade.column_exists(env.cr, "res_partner", "invoice_edi_format_store"):
        return
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE res_partner p
        SET invoice_edi_format_store = (
            SELECT jsonb_object_agg(
                e.key,
                CASE WHEN e.value = to_jsonb('oioubl_201'::text)
                    THEN to_jsonb('oioubl_21'::text) ELSE e.value END
            )
            FROM jsonb_each(p.invoice_edi_format_store) e
        )
        WHERE jsonb_typeof(p.invoice_edi_format_store) = 'object'
            AND EXISTS (
                SELECT 1 FROM jsonb_each(p.invoice_edi_format_store) e
                WHERE e.value = to_jsonb('oioubl_201'::text)
            )
        """,
    )
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE ir_default
        SET json_value = '"oioubl_21"'
        WHERE json_value = '"oioubl_201"'
            AND field_id IN (
                SELECT id FROM ir_model_fields
                WHERE model = 'res.partner' AND name = 'invoice_edi_format_store'
            )
        """,
    )
