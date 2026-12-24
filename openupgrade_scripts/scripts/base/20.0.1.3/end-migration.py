# Copyright 2026 Hunki Enterprises BV
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from collections import namedtuple

from markupsafe import Markup
from openupgradelib import openupgrade, openupgrade_200
from psycopg2 import sql

from odoo.modules.module import get_module_path


class SetOfDomainWithOrigin(dict):
    """
    Store domains for some permission/restriction with the ir.model.access id that
    enables the operation
    """

    def __init__(self, origin):
        self.origin = origin

    def add(self, domain, origin):
        if domain in self:
            self[domain].add(origin)
        else:
            self[domain] = {origin}


AccessTuple = namedtuple("AccessTuple", ("group", "model", "operation"))

# modules without code in the v20 community edition: gone without successor, or
# targets of merges in other editions (iot_base -> iot)
_modules_without_code = [
    "account_peppol_advanced_fields",
    "delivery_mondialrelay",
    "iot",
    "l10n_tr_nilvera",
    "l10n_tr_nilvera_edispatch",
    "l10n_tr_nilvera_einvoice",
    "transifex",
    "website_sale_mondialrelay",
]

# account_peppol_advanced_fields (gone in v20): v20 exports and imports these
# optional values from custom fields x_studio_peppol_* (account_edi_ubl_cii,
# tools/ubl_20_optional_fields.py)
_peppol_fields = [
    (
        "peppol_contract_document_reference",
        "x_studio_peppol_contract_document_reference_id",
        "Contract Document Reference",
    ),
    (
        "peppol_project_reference",
        "x_studio_peppol_project_reference_id",
        "Project Reference",
    ),
    (
        "peppol_despatch_document_reference",
        "x_studio_peppol_despatch_document_reference_id",
        "Despatch Document Reference",
    ),
    ("peppol_accounting_cost", "x_studio_peppol_accounting_cost", "Accounting Cost"),
]
_peppol_fields_without_target = [
    "peppol_originator_document_reference",
    "peppol_additional_document_reference",
    "peppol_delivery_location_id",
]

# replaces a restriction whose v19 domain fails in v20: nobody but administrators
_DENY_EXCEPT_ADMIN_DOMAIN = (
    "[(1, '=', 1)] if user.has_group('base.group_system') else [(0, '=', 1)]"
)


def _ir_access_manual_by_rule_group(accesstuples_manual):
    """
    Module rules count as well where they restrict a group whose model access was
    added manually, or a group implied by it (v19 ORed the rules of all groups of a
    user): the module's v20 accesses don't know about that manual access, so without
    the rule's domain the migrated permission would allow all records. This happens
    when a custom group was added to a module rule (e.g. "own documents only") or
    implies a group with such a rule, and got its own model access.

    Return the manual access tuples per (rule group, model, operation)
    """
    manual_by_rule_group = {}
    for manual in accesstuples_manual:
        if not manual.group:
            continue
        for group in manual.group | manual.group.all_implied_ids:
            manual_by_rule_group.setdefault(
                AccessTuple(group, manual.model, manual.operation), set()
            ).add(manual)
    return manual_by_rule_group


def _ir_access_add_module_rule(accesstuple2domains, manual_accesstuples, row):
    """A module rule restricts the manual accesses of the groups it applies to"""
    for manual in manual_accesstuples:
        accesstuple2domains[manual].add(row["domain_force"], row["name"])


def _ir_access_get_v19_permissions(env):
    """
    Return custom permission domains per operation as seen in v19.

    Only consider custom records, not changed module records as we don't know their
    original value at this point. The exception are module rules restricting a group
    with manual model access, or a group implied by it: in v19 they restricted the
    manual access, so they restrict the migrated permission as well.
    """
    IrModel = env["ir.model"]
    ResGroups = env["res.groups"]
    accesstuple2domains = {}
    accesstuples_manual = set()

    operation_field_mapping = {
        "c": "perm_create",
        "r": "perm_read",
        "u": "perm_write",
        "d": "perm_unlink",
    }

    def custom_record(column, model):
        return f"""
        {column} NOT IN (
            SELECT res_id
            FROM ir_model_data
            WHERE model='{model}'
            AND module NOT IN (
                '__export__', '__custom__', 'studio_customization'
            )
        )
        """

    env.cr.execute(
        f"""
        SELECT
            name, perm_create, perm_read, perm_write, perm_unlink, model_id, group_id,
            NOT {custom_record("id", "ir.model.access")} AS has_xmlid
        FROM
            ir_model_access
        WHERE
            active
        """
    )
    for row in env.cr.dictfetchall():
        for operation, field_name in operation_field_mapping.items():
            if not row[field_name]:
                continue
            group = ResGroups.browse(row["group_id"])
            model = IrModel.browse(row["model_id"])
            accesstuple = AccessTuple(group, model, operation)
            if not row["has_xmlid"]:
                accesstuples_manual.add(accesstuple)
            for implied_by_group in group.all_implied_by_ids or [group]:
                key = AccessTuple(implied_by_group, model, operation)
                accesstuple2domains[key] = SetOfDomainWithOrigin(row["name"])

    manual_by_rule_group = _ir_access_manual_by_rule_group(accesstuples_manual)
    env.cr.execute(
        f"""
        SELECT
            COALESCE(name, 'ir.rule,'||id) name, perm_create, perm_read, perm_write,
            perm_unlink, domain_force, model_id, group_id,
            {custom_record("ir_rule.id", "ir.rule")} AS is_custom
        FROM
            ir_rule
        LEFT JOIN
            rule_group_rel
        ON
            rule_group_rel.rule_group_id=ir_rule.id
        WHERE
            ir_rule.active
        AND (
            perm_create OR
            perm_read OR
            perm_write OR
            perm_unlink
        )
        """
    )

    for row in env.cr.dictfetchall():
        for operation, field_name in operation_field_mapping.items():
            if not row[field_name]:
                continue
            key = AccessTuple(
                ResGroups.browse(row["group_id"]),
                IrModel.browse(row["model_id"]),
                operation,
            )
            if not row["is_custom"]:
                _ir_access_add_module_rule(
                    accesstuple2domains, manual_by_rule_group.get(key, ()), row
                )
                continue
            # in general, don't consider domains for operations that aren't allowed
            if key not in accesstuple2domains:
                global_key = (ResGroups,) + key[1:]
                if global_key in accesstuple2domains:
                    # but if there's a blanket permission, consider the domain
                    accesstuple2domains[key] = SetOfDomainWithOrigin(
                        accesstuple2domains[global_key].origin
                    )
                elif not key.group:
                    for accesstuple, domains in accesstuple2domains.items():
                        if (
                            accesstuple.model == key.model
                            and accesstuple.operation == key.operation
                        ):
                            # also consider domains of restrictions if there are
                            # permissions for it
                            accesstuple2domains[key] = SetOfDomainWithOrigin(
                                domains.origin
                            )
                            break
                    else:
                        continue
                else:
                    continue
            accesstuple2domains[key].add(row["domain_force"], row["name"])

    return accesstuples_manual, accesstuple2domains


def _ir_access_postprocess_accesstuple2domains(
    env, accesstuples_manual, accesstuple2domains
):
    """
    Reduce accesstuple2domains to keep minimal group/domain assignments per operation,
    and remove global permissions that haven't been manually added by the user
    """
    v19_keys = set(accesstuple2domains)
    for key in list(accesstuple2domains.keys()):
        if not accesstuple2domains[key] and key not in accesstuples_manual:
            accesstuple2domains.pop(key)
            continue

        # as _ir_access_get_v19_permissions has expanded all groups, move domains up
        # the group inheritance tree to get the minimal set of permissions to add
        had_domains = bool(accesstuple2domains[key])
        for group in key.group.all_implied_ids - key.group:
            group_key = (group,) + key[1:]
            if group_key not in accesstuple2domains:
                continue
            for domain in accesstuple2domains[group_key]:
                accesstuple2domains[key].pop(domain, False)

        if not accesstuple2domains[key]:
            # keep empty (=allow all) permissions only if they were added manually and
            # didn't have domains: if all of them moved up, the permissions of the
            # implied groups grant the same, and an empty one would allow all records
            if key in accesstuples_manual and not had_domains:
                # set group_everyone for former ir.model.access records without group
                # if no other v19 access or rule applies to this model and operation
                if not key.group and not any(
                    model_key
                    for model_key in v19_keys
                    if model_key.model == key.model
                    and model_key.operation == key.operation
                    and model_key != key
                ):
                    group_everyone = env.ref("base.group_everyone")
                    accesstuple2domains[AccessTuple(*((group_everyone,) + key[1:]))] = (
                        accesstuple2domains.pop(key)
                    )
            else:
                accesstuple2domains.pop(key)


def ir_access(env):
    """
    Create ir.access records for manually created ir.model.access and ir.rule records

    This needs evaluating all pre-migration access rules in order to not create too wide
    permissions for ir.model.access records with accompanying ir.rules and not too
    narrow ones for ir.model.access records without for some group(s).

    Do not consider interactions between v19 provisioned rules and custom rules, as the
    goal here is to just migrate the custom v19 rules, not to restore the exact
    permissions existing in v19. The exception are provisioned rules restricting a
    group that has manually added model access: their domains restrict the migrated
    permission, as they did in v19.
    """
    accesstuples_manual, accesstuple2domains = _ir_access_get_v19_permissions(env)
    _ir_access_postprocess_accesstuple2domains(
        env, accesstuples_manual, accesstuple2domains
    )

    DomainTuple = namedtuple("DomainTuple", ["group", "model", "domain"])
    domaintuple2operation = {}

    for accesstuple, domains in accesstuple2domains.items():
        for domain in domains or [None]:
            key = DomainTuple(accesstuple.group, accesstuple.model, domain)
            existing_operation = domaintuple2operation.get(key, "")
            domaintuple2operation[key] = "".join(
                o
                for o in "crud"
                if o == accesstuple.operation or o in existing_operation
            )

    IrAccess = env["ir.access"]

    custom_access_active = IrAccess.browse()
    custom_access_inactive = IrAccess.browse()
    custom_access_denying = IrAccess.browse()

    for domaintuple, operation in domaintuple2operation.items():
        origins = set()
        for operation_char in operation:
            accesstuple = (domaintuple.group, domaintuple.model, operation_char)
            origins.add(accesstuple2domains[accesstuple].origin)
            origins |= accesstuple2domains[accesstuple].get(domaintuple.domain, set())
        vals = {
            "name": f"Migrated from v19 ({', '.join(origins)})",
            "operation": operation,
            "group_id": domaintuple.group.id,
            "model_id": domaintuple.model.id,
            "domain": domaintuple.domain,
        }

        try:
            with env.cr.savepoint():
                custom_access_active += IrAccess.create(vals)
        except Exception as e:  # noqa: BLE001
            if domaintuple.group:
                # an inactive permission grants less, which is safe
                openupgrade.message(
                    env.cr,
                    "base",
                    None,
                    None,
                    "Creating inactive rule for %s[%s]: %s because it fails with %s",
                    domaintuple.model.model,
                    operation,
                    domaintuple.domain,
                    e,
                )
                custom_access_inactive += IrAccess.create(
                    dict(vals, active=False, note=e)
                )
            else:
                # an inactive restriction would widen access: deny the operations
                # instead, except for administrators, who have to fix the domain
                note = Markup(
                    "<p>Original domain:</p><pre>%s</pre><p>Error:</p><pre>%s</pre>"
                ) % (domaintuple.domain, e)
                try:
                    with env.cr.savepoint():
                        custom_access_denying += IrAccess.create(
                            dict(vals, domain=_DENY_EXCEPT_ADMIN_DOMAIN, note=note)
                        )
                    openupgrade.message(
                        env.cr,
                        "base",
                        None,
                        None,
                        "Creating denying restriction for %s[%s] instead of %s because "
                        "it fails with %s",
                        domaintuple.model.model,
                        operation,
                        domaintuple.domain,
                        e,
                    )
                except Exception as e2:  # noqa: BLE001
                    openupgrade.message(
                        env.cr,
                        "base",
                        None,
                        None,
                        "Creating inactive restriction for %s[%s]: %s because it fails "
                        "with %s, and denying fails with %s",
                        domaintuple.model.model,
                        operation,
                        domaintuple.domain,
                        e,
                        e2,
                    )
                    custom_access_inactive += IrAccess.create(
                        dict(vals, active=False, note=note)
                    )

    admin_channel = "discuss.channel" in env and env.ref(
        "mail.channel_admin", raise_if_not_found=False
    )

    if (
        custom_access_active or custom_access_inactive or custom_access_denying
    ) and admin_channel:
        model_list = ""
        for access_model in (
            custom_access_active + custom_access_inactive + custom_access_denying
        ).model_id:
            model_list += (
                f'<li><a href="/odoo/ir.model/{access_model.id}">'
                f"{access_model.name}</a></li>"
            )
        inactive_access_list = ""
        for access in custom_access_inactive:
            inactive_access_list += (
                f'<li><a href="/odoo/ir.access/{access.id}">{access.name}</a></li>'
            )
        denying_access_list = ""
        for access in custom_access_denying:
            denying_access_list += (
                f'<li><a href="/odoo/ir.access/{access.id}">{access.name}</a></li>'
            )
        admin_channel.message_post(
            body=Markup(
                """
            <div class="alert alert-warning">Custom record rules and model access</div>
            <p>You have customized your model access rules.
            Note the v19 approach does not map exactly to v20, so you need to
            review and test carefully that the migrated access records for the
            following models do what you expect.</p>
            <p>Be especially cautious with group based restrictions, those will
            most likely not work the way they used to.</p>
            <p>If for example you added extra permissions with a custom ir.model.access
            record, but relied on standard ir.rules to restrict this access, the
            domains of these rules now restrict the migrated permission. Check that
            they still fit.</p>
            <p>Also ir.model.access records without a group work as restrictions in v20.
            If you really want to grant everyone some access, you'll have to set group
            <em>Everyone</em> there. The migration only did this for models that do not
            have access restrictions set in v19.</p>
            """
                + (
                    f"""
                <p>Models with custom access:</p>
                <ul>{model_list}</ul>
                """
                    if model_list
                    else ""
                )
                + (
                    f"""
                <p>Some migrated custom access records could not be activated, those
                have been created as inactive. Review the exception in the notes field
                and fix them accordingly before activating:
                </p>
                <ul>{inactive_access_list}</ul>
                """
                    if inactive_access_list
                    else ""
                )
                + (
                    f"""
                <p>Some migrated custom restrictions could not be validated. In order
                not to widen access, they deny the operations to everybody but
                administrators now. The original domain and the exception are in the
                notes field, fix the domain accordingly:
                </p>
                <ul>{denying_access_list}</ul>
                """
                    if denying_access_list
                    else ""
                )
            ),
            message_type="comment",
        )


def res_partner_is_company(env):
    """
    The migration must not change is_company. Data updates during the migration (e.g.
    of the company partners) can trigger the v20 computation, restore the v19 value
    for those and recompute what depends on it (e.g. complete_name)
    """
    legacy = openupgrade.get_legacy_name("is_company")
    env.cr.execute(
        f"""
        SELECT id FROM res_partner
        WHERE {legacy} IS NOT NULL AND is_company IS DISTINCT FROM {legacy}
        """
    )
    partner_ids = [row[0] for row in env.cr.fetchall()]
    if not partner_ids:
        return
    openupgrade.logged_query(
        env.cr,
        f"""
        UPDATE res_partner
        SET is_company={openupgrade.get_legacy_name("is_company")}
        WHERE {openupgrade.get_legacy_name("is_company")} IS NOT NULL
        AND is_company IS DISTINCT FROM {openupgrade.get_legacy_name("is_company")}
        """,
    )
    partners = env["res.partner"].browse(partner_ids)
    partners.invalidate_recordset(["is_company"])
    partners.modified(["is_company"])
    env.flush_all()


# Groups that v19 module data put on these menus and v20 module data no longer does.
# Groups that the v19 data of base put on its menus (menuitem groups) and the v20 data
# doesn't. Loading a menuitem only links its groups, so the v19 ones would stay. Derived
# from the menuitems of base/data and base/views in v19 and v20.
_menu_groups_dropped = [
    ("base", menu, "base", "group_no_one")
    for menu in (
        "ir_model_constraint_menu",
        "ir_model_data_menu",
        "ir_model_relation_menu",
        "menu_action_res_groups_privilege",
        "menu_mail_servers",
        "menu_translation_app",
        "menu_translation_export",
        "next_id_5",
        "paper_format_menuitem",
        "reporting_menuitem",
        "reports_menuitem",
    )
]


def ir_ui_menu_dropped_groups(env):
    """
    Remove the groups the v19 data put on menus of base and the v20 data doesn't,
    on menus that were loaded again (not noupdate)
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


def res_groups_dropped_implication(env):
    """
    v19 linked base.group_partner_manager to base.group_system (implied_by_ids), v20
    links it to base.group_erp_manager, which base.group_system implies. Loading the
    data only links, so remove the v19 link; administrators keep the group through
    base.group_erp_manager
    """
    system = env.ref("base.group_system")
    partner_manager = env.ref("base.group_partner_manager")
    if partner_manager not in system.implied_ids:
        return
    system.implied_ids -= partner_manager
    if partner_manager not in system.all_implied_ids:
        # base.group_erp_manager no longer implies it (changed by hand): keep the
        # v19 implication
        system.implied_ids += partner_manager


def modules_without_code(env):
    """
    Modules that v20 doesn't ship stay 'to upgrade' without code, and Odoo reports
    inconsistent states on every start. When the code is not available, they become
    uninstalled, their views, scheduled actions and menus are archived and their
    actions unbound; their data and tables stay
    """
    cr = env.cr
    names = [
        name
        for name in _modules_without_code
        if not get_module_path(name, display_warning=False)
    ]
    if not names:
        return
    cr.execute(
        """
        UPDATE ir_module_module SET state='uninstalled'
        WHERE name IN %s AND state IN ('to upgrade', 'to install', 'installed')
        RETURNING name
        """,
        (tuple(names),),
    )
    uninstalled = [row[0] for row in cr.fetchall()]
    if not uninstalled:
        return
    # their views would extend forms with fields that are gone, their scheduled
    # actions, menus and bound actions would call models and methods that are gone
    for table, model in (
        ("ir_ui_view", "ir.ui.view"),
        ("ir_cron", "ir.cron"),
        ("ir_ui_menu", "ir.ui.menu"),
    ):
        openupgrade.logged_query(
            cr,
            sql.SQL(
                """
                UPDATE {table} record SET active=FALSE
                FROM ir_model_data imd
                WHERE imd.model=%s AND imd.res_id=record.id AND imd.module IN %s
                    AND record.active
                """
            ).format(table=sql.Identifier(table)),
            (model, tuple(uninstalled)),
        )
    for table, model in (
        ("ir_act_server", "ir.actions.server"),
        ("ir_act_window", "ir.actions.act_window"),
    ):
        openupgrade.logged_query(
            cr,
            sql.SQL(
                """
                UPDATE {table} action SET binding_model_id=NULL
                FROM ir_model_data imd
                WHERE imd.model=%s AND imd.res_id=action.id AND imd.module IN %s
                    AND action.binding_model_id IS NOT NULL
                """
            ).format(table=sql.Identifier(table)),
            (model, tuple(uninstalled)),
        )
    for name in uninstalled:
        openupgrade.message(
            cr,
            "base",
            "ir_module_module",
            "state",
            "Module %s is not part of v20 and was set uninstalled, its views, "
            "scheduled actions and menus were archived, its actions unbound, its data "
            "stays",
            name,
        )


def _column_has_values(cr, column):
    if not openupgrade.column_exists(cr, "account_move", column):
        return False
    cr.execute(
        sql.SQL(
            "SELECT 1 FROM account_move WHERE {column} IS NOT NULL AND {column} != '' "
            "LIMIT 1"
        ).format(column=sql.Identifier(column))
    )
    return bool(cr.fetchone())


def peppol_advanced_fields(env):
    """
    The values of account_peppol_advanced_fields go to the custom fields that v20
    reads for the same Peppol elements; the fields are created when values exist
    """
    cr = env.cr
    if "account.move" not in env:
        return
    # each target field is created only if missing and filled only where empty,
    # so that custom fields of the same name and a second run keep their values
    for column, field_name, label in _peppol_fields:
        if not _column_has_values(cr, column):
            continue
        if field_name not in env["account.move"]._fields:
            env["ir.model.fields"].create(
                {
                    "model_id": env["ir.model"]._get_id("account.move"),
                    "name": field_name,
                    "field_description": label,
                    "ttype": "char",
                    "state": "manual",
                }
            )
        openupgrade.logged_query(
            cr,
            sql.SQL(
                "UPDATE account_move SET {field}={column} "
                "WHERE {column} IS NOT NULL AND {column} != '' AND {field} IS NULL"
            ).format(field=sql.Identifier(field_name), column=sql.Identifier(column)),
        )
    for column in _peppol_fields_without_target:
        if _column_has_values(cr, column):
            openupgrade.message(
                cr,
                "base",
                "account_move",
                column,
                "v20 has no Peppol field for %s of account_peppol_advanced_fields, "
                "the values stay in the column",
                column,
            )


def res_company_logo_web(env):
    """
    v20 stores res.company#logo_web as attachment, v19 as base64 in a column, and
    the update doesn't compute it: /logo.png (notification mails, login page) would
    show the placeholder of Odoo until somebody changes the logo
    """
    env["res.company"].search([])._compute_logo_web()


@openupgrade.migrate()
def migrate(env, version):
    openupgrade.disable_invalid_filters(env)
    peppol_advanced_fields(env)
    modules_without_code(env)
    ir_access(env)
    openupgrade_200.migrate_qweb_fields(env, "ir.ui.view", "arch_db", "arch_prev")
    ir_ui_menu_dropped_groups(env)
    res_groups_dropped_implication(env)
    res_partner_is_company(env)
    res_company_logo_web(env)
