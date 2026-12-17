# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade

_menu_groups_dropped = [
    # (menu module, menu name, group module, group name)
    (
        "sale_management",
        "sale_order_template_menu",
        "sale_management",
        "group_sale_order_template",
    ),
]


def ir_ui_menu_dropped_groups(env):
    """
    Loading a menuitem only links its groups: remove the groups the v19 data put
    on menus of this module and the v20 data doesn't, on menus loaded again
    """
    openupgrade.logged_query(
        env.cr,
        """
        DELETE FROM ir_ui_menu_group_rel rel
        USING ir_model_data menu, ir_model_data grp
        WHERE menu.model='ir.ui.menu' AND menu.res_id=rel.menu_id
        AND NOT COALESCE(menu.noupdate, FALSE)
        AND grp.model='res.groups' AND grp.res_id=rel.gid
        AND (menu.module, menu.name, grp.module, grp.name) IN %s
        """,
        (tuple(_menu_groups_dropped),),
    )


def res_company_sale_order_template(env):
    """
    v19 put the default quotation template of the company
    (res.company#sale_order_template_id) on new orders, except on orders of the
    eCommerce. v20 has no such setting; a company default of
    sale.order#sale_order_template_id does the same. As such a default applies
    to eCommerce orders as well, it is not created when website_sale is
    installed. Existing defaults of the field win, as they did in v19.
    """
    if not openupgrade.column_exists(env.cr, "res_company", "sale_order_template_id"):
        return
    if env["ir.module.module"].search_count(
        [
            ("name", "=", "website_sale"),
            ("state", "in", ("installed", "to upgrade", "to install")),
        ]
    ):
        openupgrade.message(
            env.cr,
            "sale_management",
            "res_company",
            "sale_order_template_id",
            "The default quotation templates of the companies are not kept, as "
            "a default of the order would apply to eCommerce orders as well.",
        )
        return
    field = env["ir.model.fields"]._get("sale.order", "sale_order_template_id")
    env.cr.execute(
        """
        SELECT rc.id, rc.sale_order_template_id
        FROM res_company rc
        JOIN sale_order_template sot ON sot.id = rc.sale_order_template_id
        WHERE NOT EXISTS (
            SELECT 1 FROM ir_default d
            WHERE d.field_id = %s
                AND d.user_id IS NULL
                AND d.condition IS NULL
                AND (d.company_id = rc.id OR d.company_id IS NULL)
        )
        """,
        (field.id,),
    )
    IrDefault = env["ir.default"]
    for company_id, template_id in env.cr.fetchall():
        IrDefault.set(
            "sale.order", "sale_order_template_id", template_id, company_id=company_id
        )


@openupgrade.migrate()
def migrate(env, version):
    ir_ui_menu_dropped_groups(env)
    res_company_sale_order_template(env)
