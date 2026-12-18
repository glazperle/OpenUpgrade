# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from lxml import etree
from openupgradelib import openupgrade

from odoo.tools import file_open
from odoo.tools.convert import _eval_xml, xml_import

LEAVE_TYPE_COLUMN = openupgrade.get_legacy_name("leave_type_id")
LEAVE_TYPE_COPY_COLUMN = openupgrade.get_legacy_name("leave_type_copy_id")

# fields of hr.leave.type that hr.work.entry.type has in v20, same name and type
_leave_type_fields = [
    "allocation_notif_subtype_id",
    "allocation_validation_type",
    "allow_request_on_top",
    "allows_negative",
    "color",
    "create_calendar_meeting",
    "employee_requests",
    "hide_on_dashboard",
    "include_public_holidays_in_duration",
    "leave_notif_subtype_id",
    "leave_validation_type",
    "max_allowed_negative",
    "name",
    "request_unit",
    "requires_allocation",
    "sequence",
    "support_document",
    "unpaid",
]


def _leave_type_condition(env):
    """SQL condition: the leave type of the work entry type wet (copies included)"""
    if openupgrade.column_exists(env.cr, "hr_work_entry_type", LEAVE_TYPE_COPY_COLUMN):
        return f"lt.id IN (wet.{LEAVE_TYPE_COLUMN}, wet.{LEAVE_TYPE_COPY_COLUMN})"
    return f"lt.id=wet.{LEAVE_TYPE_COLUMN}"


def data_writes(env):
    """
    The data of hr_holidays sets up the time types with writes (by code, e.g. the
    legal leave types 016.00 of all countries) that only run on install. Run them as
    a new install does, except on the types that were leave types: they get their
    own values after
    """
    with file_open("hr_holidays/data/hr_work_entry_type_data.xml", "rb") as data_file:
        tree = etree.parse(data_file)
    env.cr.execute(
        f"""
        SELECT wet.id FROM hr_work_entry_type wet
        WHERE EXISTS (
            SELECT 1 FROM hr_leave_type lt WHERE {_leave_type_condition(env)}
        )
        """
    )
    leave_type_ids = {row[0] for row in env.cr.fetchall()}
    importer = xml_import(env, "hr_holidays", {}, mode="init")
    work_entry_types = env["hr.work.entry.type"].with_context(active_test=False)
    for function in tree.xpath(
        "//function[@model='hr.work.entry.type'][@name='write']"
    ):
        args = [
            _eval_xml(importer, node, env) for node in function.iterchildren("value")
        ]
        if function.get("eval") or len(args) != 2 or not isinstance(args[1], dict):
            # not the form of hr_holidays' data (ids, values): run as on install
            _eval_xml(importer, function, env)
            continue
        ids, values = args
        if not isinstance(ids, list | tuple):
            ids = [ids] if ids else []
        work_entry_types.browse(set(ids) - leave_type_ids).write(values)


def leave_type_values(env):
    """
    The work entry types that were leave types get the values of the leave type,
    also over the noupdate changes of the v20 data: they are how the time off was set
    up. An archived leave type is no longer selectable in time off; working time types
    always count for accruals in v20
    """
    assignments = ", ".join(f"{field}=lt.{field}" for field in _leave_type_fields)
    openupgrade.logged_query(
        env.cr,
        f"""
        UPDATE hr_work_entry_type wet SET {assignments},
            active=wet.active OR lt.active,
            time_off_selectable=lt.active,
            count_as=CASE WHEN lt.time_type='other' THEN 'working_time'
                ELSE 'absence' END,
            resource_calendar_selectable=lt.time_type='other',
            unit_of_measure=CASE WHEN lt.request_unit='hour' THEN 'hour'
                ELSE 'day' END,
            elligible_for_accrual_rate=lt.elligible_for_accrual_rate
                OR lt.time_type='other'
        FROM hr_leave_type lt
        WHERE {_leave_type_condition(env)}
        """,
    )


# time types of hr_work_entry whose name the noupdate changes set: their old
# translations go, the module's translations of the new names are loaded later
_renamed_work_entry_types = [
    "l10n_be_work_entry_type_phc",
    "l10n_eg_work_entry_type_death",
    "l10n_eg_work_entry_type_hajj",
    "l10n_eg_work_entry_type_marriage",
    "l10n_eg_work_entry_type_maternity",
    "l10n_kw_work_entry_type_annual_leave",
    "l10n_kw_work_entry_type_compassionate_leave",
    "l10n_kw_work_entry_type_hajj_leave",
    "l10n_kw_work_entry_type_maternity_leave",
    "l10n_kw_work_entry_type_sick_leave",
    "l10n_kw_work_entry_type_study_leave",
    "l10n_om_work_entry_type_fdrcl",
    "l10n_om_work_entry_type_hajj",
    "l10n_om_work_entry_type_iddah",
    "l10n_om_work_entry_type_maternity",
    "l10n_om_work_entry_type_paternity",
    "l10n_om_work_entry_type_sdrcl",
    "l10n_om_work_entry_type_sick_leave_0",
    "l10n_om_work_entry_type_sick_leave_100",
    "l10n_om_work_entry_type_sick_leave_35",
    "l10n_om_work_entry_type_sick_leave_50",
    "l10n_om_work_entry_type_sick_leave_75",
    "l10n_sa_work_entry_type_hajj",
    "l10n_sa_work_entry_type_iddah",
    "l10n_sa_work_entry_type_marriage",
    "l10n_sa_work_entry_type_paternity",
    "l10n_sa_work_entry_type_study",
]


def add_users_to_employee_group(env):
    """
    The permissions of the employees on time off are given to a new group in v20,
    which only the new users get: it was base.group_user in v19, give it to the
    existing internal users
    """
    openupgrade.logged_query(
        env.cr,
        """
        INSERT INTO res_groups_users_rel (gid, uid)
        SELECT imd.res_id, users.id
        FROM res_users users, ir_model_data imd
        WHERE NOT users.share AND imd.module = 'hr_holidays'
            AND imd.name = 'group_hr_holidays_employee' AND imd.model = 'res.groups'
        ON CONFLICT DO NOTHING
        """,
    )


@openupgrade.migrate()
def migrate(env, version):
    # the file sets up time types of hr_work_entry's data; a type that a database
    # doesn't have can't be created from here (only part of its values)
    openupgrade.load_data(
        env, "hr_holidays", "20.0.1.6/noupdate_changes.xml", mode="init_no_create"
    )
    openupgrade.delete_record_translations(
        env.cr, "hr_work_entry", _renamed_work_entry_types, ["name"]
    )
    add_users_to_employee_group(env)
    data_writes(env)
    env.flush_all()
    leave_type_values(env)
    env["hr.work.entry.type"].invalidate_model()
