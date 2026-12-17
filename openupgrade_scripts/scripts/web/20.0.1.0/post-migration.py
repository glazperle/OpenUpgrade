# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade

# v19 layouts came with their own table style, v20 has a separate table design
_layout_table_designs = [
    ("external_layout_bold", "bold"),
    ("external_layout_boxed", "boxed"),
    ("external_layout_striped", "striped"),
    ("external_layout_folder", "striped"),
    ("external_layout_wave", "striped"),
    ("external_layout_bubble", "bubble"),
]

_removed_layouts = [
    "external_layout_bold",
    "external_layout_boxed",
    "external_layout_striped",
]


def res_company_report_tables_id(env):
    """
    Keep the table style of the v19 layout of each company as its table design
    """
    for layout, table_design in _layout_table_designs:
        openupgrade.logged_query(
            env.cr,
            """
            UPDATE res_company
            SET report_tables_id=%s
            FROM ir_model_data imd
            WHERE imd.module='web' AND imd.model='ir.ui.view' AND imd.name=%s
            AND imd.res_id=res_company.external_report_layout_id
            """,
            (table_design, layout),
        )


def res_company_external_report_layout_id(env):
    """
    The bold, boxed and striped layouts are gone in v20: their companies get the
    standard layout, which v20 also uses for companies without a layout
    """
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE res_company
        SET external_report_layout_id=(
            SELECT res_id FROM ir_model_data
            WHERE module='web' AND model='ir.ui.view'
            AND name='external_layout_standard'
        )
        WHERE external_report_layout_id IN (
            SELECT res_id FROM ir_model_data
            WHERE module='web' AND model='ir.ui.view' AND name IN %s
        )
        """,
        (tuple(_removed_layouts),),
    )


@openupgrade.migrate()
def migrate(env, version):
    res_company_report_tables_id(env)
    res_company_external_report_layout_id(env)
