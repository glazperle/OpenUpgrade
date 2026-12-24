# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import re

from lxml import etree
from openupgradelib import openupgrade
from psycopg2 import sql

from odoo.tools import file_open

# hr.leave.type is merged into hr.work.entry.type. This column of hr_work_entry_type
# holds the v19 leave type of each type; modules extending hr.leave.type use it to
# move their values
LEAVE_TYPE_COLUMN = openupgrade.get_legacy_name("leave_type_id")
# the leave type of a copy of a type without country for the companies of a country
LEAVE_TYPE_COPY_COLUMN = openupgrade.get_legacy_name("leave_type_copy_id")
MERGED_MODELS = ("hr.leave.type", "hr.work.entry.type")

# the work entry types of the standard leave types, used when hr_work_entry_holidays
# wasn't installed (it held the link in v19)
_standard_links = {
    "leave_type_compensatory_days": "generic_work_entry_type_compensatory",
    "leave_type_paid_time_off": "generic_work_entry_type_legal_leave",
    "leave_type_sick_time_off": "generic_work_entry_type_sick_leave",
    "leave_type_unpaid": "generic_work_entry_type_unpaid_leave",
}

_field_renames = [
    (
        "hr.leave.accrual.level",
        "hr_leave_accrual_level",
        "postpone_max_days",
        "max_carriedover_duration",
    ),
]

# fields pointing to hr.leave.type (or named differently on the report) in saved
# filters and export templates: the columns are migrated on their own
_leave_type_references = [
    ("hr.employee", "current_leave_id", "current_work_entry_type_id"),
    ("hr.leave", "holiday_status_id", "work_entry_type_id"),
    ("hr.leave.accrual.plan", "time_off_type_id", "work_entry_type_id"),
    ("hr.leave.allocation", "holiday_status_id", "work_entry_type_id"),
    ("hr.leave.employee.type.report", "leave_type", "work_entry_type_id"),
    ("hr.leave.report", "holiday_status_id", "work_entry_type_id"),
    ("hr.leave.report.calendar", "holiday_status_id", "work_entry_type_id"),
]
_date_references = [
    ("hr.leave.report.calendar", "start_datetime", "request_date_from"),
    ("hr.leave.report.calendar", "stop_datetime", "request_date_to"),
]

_copied_columns = {
    "hr_leave_allocation": [
        ("lastcall", None, None),
        ("accrual_plan_id", None, None),
    ],
}


def _single_country(env):
    """The country of all companies with a country, if they have the same"""
    cr = env.cr
    cr.execute(
        """
        SELECT DISTINCT partner.country_id
        FROM res_company company
        JOIN res_partner partner ON partner.id=company.partner_id
        WHERE company.active AND partner.country_id IS NOT NULL
        """
    )
    countries = [row[0] for row in cr.fetchall()]
    return countries[0] if len(countries) == 1 else None


def _has_country_types(env, country_id):
    """
    Whether the company will see time types of its country in v20 anyway: active
    types of the country exist (data of hr_work_entry, made by hand ...) or the data
    of hr_holidays creates some
    """
    env.cr.execute(
        "SELECT 1 FROM hr_work_entry_type WHERE country_id=%s AND active LIMIT 1",
        (country_id,),
    )
    if env.cr.fetchone():
        return True
    env.cr.execute(
        """
        SELECT module, name FROM ir_model_data
        WHERE model='res.country' AND res_id=%s
        """,
        (country_id,),
    )
    refs = {f"{module}.{name}" for module, name in env.cr.fetchall()}
    return any(
        record.get("ref") in refs
        for record in _data_tree().xpath(
            "//record[@model='hr.work.entry.type']/field[@name='country_id']"
        )
    )


def _leave_types(env):
    """
    The v19 leave types with their country, the work entry type v19 linked them to
    (module hr_work_entry_holidays) or that is linked to their xmlid, and their
    xmlid; standard types first.

    In v19 a leave type without country applied to all companies, and the leave
    types that people created got the country of their company. In v20 a company
    sees the time types of its country if there are any, else those without
    country. When all companies with a country have the same country:

    - if the company sees time types of its country anyway (v20 data, made by
      hand), the leave types without country get it, so that they stay selectable
    - otherwise the leave types of that country lose it, so that the company keeps
      the generic types of the data (work, public holiday ...) next to them

    Companies without country only see types without country in v20: reported.
    """
    cr = env.cr
    single_country = _single_country(env)
    country = "lt.country_id"
    if single_country and _has_country_types(env, single_country):
        country = "COALESCE(lt.country_id, %(country)s)"
    elif single_country:
        country = "NULLIF(lt.country_id, %(country)s)"
    if single_country:
        cr.execute(
            """
            SELECT company.name FROM res_company company
            JOIN res_partner partner ON partner.id=company.partner_id
            WHERE company.active AND partner.country_id IS NULL
            """
        )
        for (name,) in cr.fetchall():
            openupgrade.message(
                cr,
                "hr_holidays",
                "res_company",
                "country_id",
                "Company %s has no country: it only sees the time types without "
                "country in v20",
                name,
            )
    cr.execute("SELECT count(*) FROM res_company WHERE active")
    if cr.fetchone()[0] > 1:
        cr.execute(
            """
            SELECT lt.name->>'en_US', company.name
            FROM hr_leave_type lt
            JOIN res_company company ON company.id=lt.company_id
            """
        )
        for leave_type_name, company_name in cr.fetchall():
            openupgrade.message(
                cr,
                "hr_holidays",
                "hr_leave_type",
                "company_id",
                "Leave type %s was limited to company %s: v20 time types have no "
                "company, the companies of its country can use it",
                leave_type_name,
                company_name,
            )
    if openupgrade.column_exists(cr, "hr_leave_type", "work_entry_type_id"):
        link = "lt.work_entry_type_id"
    else:
        link = "NULL::integer"
    cr.execute(
        f"""
        SELECT * FROM (
            SELECT DISTINCT ON (lt.id)
                lt.id, {country}, {link}, imd.name
            FROM hr_leave_type lt
            LEFT JOIN ir_model_data imd
                ON imd.model='hr.leave.type' AND imd.res_id=lt.id
                    AND imd.module='hr_holidays'
            ORDER BY lt.id, imd.id
        ) leave_type
        ORDER BY name IS NULL, id
        """,
        {"country": single_country},
    )
    rows = cr.fetchall()
    result = []
    for leave_type_id, country_id, linked_type_id, xml_name in rows:
        if not linked_type_id and xml_name in _standard_links:
            cr.execute(
                """
                SELECT res_id FROM ir_model_data
                WHERE module='hr_work_entry' AND name=%s
                    AND model='hr.work.entry.type'
                """,
                (_standard_links[xml_name],),
            )
            row = cr.fetchone()
            linked_type_id = row and row[0]
        result.append((leave_type_id, country_id, linked_type_id, xml_name))
    return result


def _data_tree():
    with file_open("hr_holidays/data/hr_work_entry_type_data.xml", "rb") as data_file:
        return etree.parse(data_file)


def _data_xmlids():
    """{xmlid: code} of the work entry types in hr_holidays' data"""
    return {
        record.get("id"): record.xpath("string(field[@name='code'])").strip()
        for record in _data_tree().xpath("//record[@model='hr.work.entry.type']")
    }


def _merge_target(env, leave_type, taken, data_xmlids):
    """
    The work entry type a leave type becomes, as (type id, None), or (None, xmlid)
    when the type of the v20 data is still to be created, or (None, None):

    - for a localized leave type l10n_<cc>_leave_type_<name>, the type
      l10n_<cc>_work_entry_type_<name> of the v20 data
    - else the type v19 linked it to, if it is of the same country (or both have
      none), or the type of the leave type's country with the same code

    A type takes one leave type only.
    """
    cr = env.cr
    _leave_type_id, country_id, linked_type_id, xml_name = leave_type
    match = re.match(r"^l10n_([a-z]+)_leave_type_(.+)$", xml_name or "")
    if match:
        name = f"l10n_{match[1]}_work_entry_type_{match[2]}"
        cr.execute(
            """
            SELECT wet.id, wet.country_id FROM ir_model_data imd
            JOIN hr_work_entry_type wet ON wet.id=imd.res_id
            WHERE imd.module='hr_work_entry' AND imd.name=%s
                AND imd.model='hr.work.entry.type'
            """,
            (name,),
        )
        row = cr.fetchone()
        if row and row[0] not in taken and row[1] == country_id:
            return row[0], None
        if not row and f"hr_work_entry.{name}" in data_xmlids:
            return None, name
    if not linked_type_id:
        return None, None
    cr.execute(
        "SELECT code, country_id FROM hr_work_entry_type WHERE id=%s",
        (linked_type_id,),
    )
    code, linked_country_id = cr.fetchone()
    target = None
    if linked_country_id == country_id:
        target = linked_type_id
    elif country_id and not linked_country_id:
        cr.execute(
            """
            SELECT id FROM hr_work_entry_type
            WHERE code=%s AND country_id=%s ORDER BY active DESC, id LIMIT 1
            """,
            (code, country_id),
        )
        row = cr.fetchone()
        target = row and row[0]
    if target in taken:
        return None, None
    return target, None


def _new_type_code(env, leave_type_id, linked_type_id, country_id):
    cr = env.cr
    base = "LEAVE_TYPE"
    if linked_type_id:
        cr.execute("SELECT code FROM hr_work_entry_type WHERE id=%s", (linked_type_id,))
        base = cr.fetchone()[0]
    code = f"{base}_{leave_type_id}"
    suffix = 0
    while True:
        cr.execute(
            """
            SELECT 1 FROM hr_work_entry_type
            WHERE code=%s AND country_id IS NOT DISTINCT FROM %s
            """,
            (code, country_id),
        )
        if not cr.fetchone():
            return code
        suffix += 1
        code = f"{base}_{leave_type_id}_{suffix}"


def merge_leave_types(env):
    """
    Each leave type becomes a work entry type: the one v19 linked it to, as v20 does
    with the standard data (e.g. Paid Time Off and the legal leave type 016.00), when
    no other leave type took it and it is of the same country, or the localized type
    of the same name. Otherwise a new work entry type with the values of the leave
    type. The values of the leave type are set in the post-migration, when the
    columns exist
    """
    cr = env.cr
    openupgrade.add_columns(
        env,
        [
            (
                "hr.work.entry.type",
                LEAVE_TYPE_COLUMN,
                "integer",
                None,
                "hr_work_entry_type",
            )
        ],
    )
    taken = set()
    data_xmlids = _data_xmlids()
    for leave_type in _leave_types(env):
        leave_type_id, country_id, linked_type_id, _xml_name = leave_type
        target, xmlid = _merge_target(env, leave_type, taken, data_xmlids)
        if target:
            taken.add(target)
            openupgrade.logged_query(
                cr,
                f"""
                UPDATE hr_work_entry_type wet
                SET {LEAVE_TYPE_COLUMN}=lt.id, active=wet.active OR lt.active
                FROM hr_leave_type lt
                WHERE lt.id=%s AND wet.id=%s
                """,
                (leave_type_id, target),
            )
            continue
        code = _new_type_code(env, leave_type_id, linked_type_id, country_id)
        data_code = xmlid and data_xmlids.get(f"hr_work_entry.{xmlid}")
        if data_code:
            # the code of the v20 data, the data load skips the existing record
            cr.execute(
                """
                SELECT 1 FROM hr_work_entry_type
                WHERE code=%s AND country_id IS NOT DISTINCT FROM %s
                """,
                (data_code, country_id),
            )
            if not cr.fetchone():
                code = data_code
        cr.execute(
            f"""
            INSERT INTO hr_work_entry_type (
                {LEAVE_TYPE_COLUMN}, name, code, sequence, color, active, country_id,
                count_as, amount_rate, resource_calendar_selectable,
                create_uid, create_date, write_uid, write_date
            )
            SELECT
                lt.id, lt.name, %(code)s, lt.sequence, lt.color, lt.active,
                %(country)s,
                CASE WHEN lt.time_type='other' THEN 'working_time' ELSE 'absence' END,
                COALESCE(linked.amount_rate, 1.0), lt.time_type='other',
                lt.create_uid, lt.create_date, lt.write_uid, lt.write_date
            FROM hr_leave_type lt
            LEFT JOIN hr_work_entry_type linked ON linked.id=%(linked)s
            WHERE lt.id=%(leave_type)s
            RETURNING id
            """,
            {
                "code": code,
                "country": country_id,
                "linked": linked_type_id,
                "leave_type": leave_type_id,
            },
        )
        new_id = cr.fetchone()[0]
        if xmlid:
            # the record of the v20 data, which then isn't created again
            openupgrade.add_xmlid(
                cr, "hr_work_entry", xmlid, "hr.work.entry.type", new_id, noupdate=True
            )


def report_responsibles(env):
    """
    v19 notified the responsibles of the leave type for the approval by HR; v20
    notifies the HR responsible of the employee (hr.version). Reported per type when
    they differ, hr_responsible_id stays as it is
    """
    cr = env.cr
    if not openupgrade.table_exists(cr, "hr_leave_type_res_users_rel"):
        return
    cr.execute(
        """
        WITH used AS (
            SELECT holiday_status_id AS type_id, employee_id FROM hr_leave
            UNION SELECT holiday_status_id, employee_id FROM hr_leave_allocation
        ), responsibles AS (
            SELECT rel.hr_leave_type_id AS type_id,
                array_agg(DISTINCT rel.res_users_id ORDER BY rel.res_users_id) AS ids
            FROM hr_leave_type_res_users_rel rel GROUP BY rel.hr_leave_type_id
        ), hr_responsibles AS (
            SELECT used.type_id,
                array_agg(DISTINCT version.hr_responsible_id
                    ORDER BY version.hr_responsible_id) AS ids
            FROM used
            JOIN hr_version version ON version.employee_id=used.employee_id
            WHERE version.hr_responsible_id IS NOT NULL
            GROUP BY used.type_id
        )
        SELECT lt.id, lt.name->>'en_US', responsibles.ids, hr_responsibles.ids
        FROM hr_leave_type lt
        JOIN responsibles ON responsibles.type_id=lt.id
        LEFT JOIN hr_responsibles ON hr_responsibles.type_id=lt.id
        WHERE hr_responsibles.ids IS DISTINCT FROM responsibles.ids
        """
    )
    for type_id, name, responsible_ids, hr_responsible_ids in cr.fetchall():
        openupgrade.message(
            cr,
            "hr_holidays",
            "hr_leave_type",
            "responsible_ids",
            "Leave type %s (%s) notified the users %s for the approval by HR; v20 "
            "notifies the HR responsible of each employee (users %s)",
            name,
            type_id,
            responsible_ids,
            hr_responsible_ids or [],
        )


def fill_time_off_selectable(env):
    """
    Work entry types that people created in v19 were no time off types. The types of
    v19 data follow v20 (noupdate changes), the leave types are set in post-migration
    """
    openupgrade.add_columns(
        env,
        [
            (
                "hr.work.entry.type",
                "time_off_selectable",
                "boolean",
                True,
                "hr_work_entry_type",
            )
        ],
    )
    openupgrade.logged_query(
        env.cr,
        f"""
        UPDATE hr_work_entry_type wet SET time_off_selectable=FALSE
        WHERE wet.{LEAVE_TYPE_COLUMN} IS NULL AND NOT EXISTS (
            SELECT 1 FROM ir_model_data imd
            WHERE imd.model='hr.work.entry.type' AND imd.res_id=wet.id
                AND imd.module NOT IN ('__export__', '__import__')
        )
        """,
    )


def fill_work_entry_types(env):
    cr = env.cr
    openupgrade.add_columns(
        env,
        [
            ("hr.leave", "work_entry_type_id", "many2one", None, "hr_leave"),
            (
                "hr.leave.allocation",
                "work_entry_type_id",
                "many2one",
                None,
                "hr_leave_allocation",
            ),
            (
                "hr.leave.accrual.plan",
                "work_entry_type_id",
                "many2one",
                None,
                "hr_leave_accrual_plan",
            ),
        ],
    )
    for table, column in (
        ("hr_leave", "holiday_status_id"),
        ("hr_leave_allocation", "holiday_status_id"),
        ("hr_leave_accrual_plan", "time_off_type_id"),
    ):
        openupgrade.logged_query(
            cr,
            f"""
            UPDATE {table} t SET work_entry_type_id=wet.id
            FROM hr_work_entry_type wet
            WHERE wet.{LEAVE_TYPE_COLUMN}=t.{column}
            """,
        )


def merge_references(env):
    """
    Like openupgrade.merge_models: the records that point to a leave type with a
    model and an id (messages, followers, attachments, activities, xmlids ...) point
    to its work entry type. merge_models itself fails on v20 when a reference field
    has no model id field (get_many2one_references returns None for it)
    """
    cr = env.cr
    cr.execute("SELECT model, id FROM ir_model WHERE model IN %s", (MERGED_MODELS,))
    model_ids = dict(cr.fetchall())
    for (
        model_name,
        res_id_column,
        model_name_column,
        model_id_column,
    ) in openupgrade.get_many2one_references(cr):
        table = openupgrade.get_model2table(model_name)
        if model_name == "mail.followers" or not openupgrade.table_exists(cr, table):
            continue
        if not openupgrade.column_exists(cr, table, res_id_column):
            continue
        has_name = model_name_column and openupgrade.column_exists(
            cr, table, model_name_column
        )
        has_id = model_id_column and openupgrade.column_exists(
            cr, table, model_id_column
        )
        if has_name:
            where = sql.SQL("t.{}=%(old_model)s").format(
                sql.Identifier(model_name_column)
            )
        elif has_id:
            where = sql.SQL("t.{}=%(old_model_id)s").format(
                sql.Identifier(model_id_column)
            )
        else:
            continue
        sets = [sql.SQL("{}=wet.id").format(sql.Identifier(res_id_column))]
        if has_name:
            sets.append(
                sql.SQL("{}=%(new_model)s").format(sql.Identifier(model_name_column))
            )
        if has_id:
            sets.append(
                sql.SQL("{}=%(new_model_id)s").format(sql.Identifier(model_id_column))
            )
        openupgrade.logged_query(
            cr,
            sql.SQL(
                """
                UPDATE {table} t SET {sets}
                FROM hr_work_entry_type wet
                WHERE {where} AND wet.{leave_type}=t.{res_id}
                """
            ).format(
                table=sql.Identifier(table),
                sets=sql.SQL(", ").join(sets),
                where=where,
                leave_type=sql.Identifier(LEAVE_TYPE_COLUMN),
                res_id=sql.Identifier(res_id_column),
            ),
            {
                "old_model": "hr.leave.type",
                "new_model": "hr.work.entry.type",
                "old_model_id": model_ids.get("hr.leave.type"),
                "new_model_id": model_ids.get("hr.work.entry.type"),
            },
        )
    if openupgrade.table_exists(cr, "mail_followers"):
        # a partner follows a record once
        openupgrade.logged_query(
            cr,
            f"""
            UPDATE mail_followers mf
            SET res_model='hr.work.entry.type', res_id=wet.id
            FROM hr_work_entry_type wet
            WHERE mf.res_model='hr.leave.type' AND wet.{LEAVE_TYPE_COLUMN}=mf.res_id
                AND NOT EXISTS (
                    SELECT 1 FROM mail_followers other
                    WHERE other.res_model='hr.work.entry.type'
                        AND other.res_id=wet.id AND other.partner_id=mf.partner_id
                )
            """,
        )


def _copy_row(cr, table, row_id, values):
    """Insert a copy of a row with other values, return its id"""
    cr.execute(
        """
        SELECT column_name FROM information_schema.columns
        WHERE table_name=%s AND column_name != 'id'
        """,
        (table,),
    )
    columns = [row[0] for row in cr.fetchall()]
    selected = [
        sql.Placeholder(column) if column in values else sql.Identifier(column)
        for column in columns
    ]
    cr.execute(
        sql.SQL(
            "INSERT INTO {table} ({columns}) SELECT {selected} FROM {table} "
            "WHERE id=%(row_id)s RETURNING id"
        ).format(
            table=sql.Identifier(table),
            columns=sql.SQL(", ").join(map(sql.Identifier, columns)),
            selected=sql.SQL(", ").join(selected),
        ),
        dict(values, row_id=row_id),
    )
    return cr.fetchone()[0]


def _copy_accrual_plan(cr, plan_id, work_entry_type_id):
    """Copy an accrual plan with its levels for another time type"""
    new_plan_id = _copy_row(
        cr, "hr_leave_accrual_plan", plan_id, {"work_entry_type_id": work_entry_type_id}
    )
    cr.execute(
        "SELECT id FROM hr_leave_accrual_level WHERE accrual_plan_id=%s", (plan_id,)
    )
    for (level_id,) in cr.fetchall():
        _copy_row(
            cr, "hr_leave_accrual_level", level_id, {"accrual_plan_id": new_plan_id}
        )
    return new_plan_id


def accrual_plan_types(env):
    """
    v19 accrual plans without time off type served any type, and only a view domain
    kept the type of a plan and of its allocations equal; v20 requires them to be
    equal. A plan without type gets the type of most of its allocations; for each
    other type of its allocations, a copy of the plan takes these allocations
    """
    cr = env.cr
    cr.execute(
        """
        SELECT plan.id, plan.work_entry_type_id, allocation.work_entry_type_id,
            count(*)
        FROM hr_leave_accrual_plan plan
        JOIN hr_leave_allocation allocation ON allocation.accrual_plan_id=plan.id
        WHERE allocation.work_entry_type_id IS NOT NULL
            AND plan.work_entry_type_id IS DISTINCT FROM allocation.work_entry_type_id
        GROUP BY plan.id, plan.work_entry_type_id, allocation.work_entry_type_id
        ORDER BY plan.id, count(*) DESC, allocation.work_entry_type_id
        """
    )
    typed = set()
    for plan_id, plan_type_id, type_id, _count in cr.fetchall():
        if not plan_type_id and plan_id not in typed:
            typed.add(plan_id)
            cr.execute(
                "UPDATE hr_leave_accrual_plan SET work_entry_type_id=%s WHERE id=%s",
                (type_id, plan_id),
            )
            continue
        new_plan_id = _copy_accrual_plan(cr, plan_id, type_id)
        cr.execute(
            """
            UPDATE hr_leave_allocation SET accrual_plan_id=%s
            WHERE accrual_plan_id=%s AND work_entry_type_id=%s
            """,
            (new_plan_id, plan_id, type_id),
        )
        openupgrade.message(
            cr,
            "hr_holidays",
            "hr_leave_accrual_plan",
            "work_entry_type_id",
            "Accrual plan %s served several time types, v20 requires one: copy %s "
            "for the allocations of type %s",
            plan_id,
            new_plan_id,
            type_id,
        )


def _companies_by_country(env):
    """{country id: company ids} of the active companies with a country"""
    env.cr.execute(
        """
        SELECT partner.country_id, array_agg(company.id)
        FROM res_company company
        JOIN res_partner partner ON partner.id=company.partner_id
        WHERE company.active AND partner.country_id IS NOT NULL
        GROUP BY partner.country_id
        """
    )
    return dict(env.cr.fetchall())


def country_copies(env):
    """
    With companies in several countries, a company of a country with time types of
    its own only sees these in v20, not the types without country that v19 offered
    it. For each such country, each type that was a leave type without country gets
    a copy of that country (or the type of that country with the same code), and
    the time off, allocations and accrual plans of the employees of its companies
    move to it
    """
    cr = env.cr
    companies = _companies_by_country(env)
    if len(companies) < 2:
        return
    countries = [
        country_id
        for country_id in sorted(companies)
        if _has_country_types(env, country_id)
    ]
    if not countries:
        return
    openupgrade.add_columns(
        env,
        [
            (
                "hr.work.entry.type",
                LEAVE_TYPE_COPY_COLUMN,
                "integer",
                None,
                "hr_work_entry_type",
            )
        ],
    )
    cr.execute(
        sql.SQL(
            """
            SELECT wet.id, wet.{column}, wet.code
            FROM hr_work_entry_type wet
            WHERE wet.{column} IS NOT NULL AND wet.country_id IS NULL
            ORDER BY wet.id
            """
        ).format(column=sql.Identifier(LEAVE_TYPE_COLUMN))
    )
    types = cr.fetchall()
    for country_id in countries:
        cr.execute("SELECT code FROM res_country WHERE id=%s", (country_id,))
        country_code = cr.fetchone()[0]
        for type_id, leave_type_id, code in types:
            cr.execute(
                sql.SQL(
                    """
                    SELECT id FROM hr_work_entry_type
                    WHERE code=%s AND country_id=%s AND active
                        AND {column} IS NULL AND {copy_column} IS NULL
                    ORDER BY id LIMIT 1
                    """
                ).format(
                    column=sql.Identifier(LEAVE_TYPE_COLUMN),
                    copy_column=sql.Identifier(LEAVE_TYPE_COPY_COLUMN),
                ),
                (code, country_id),
            )
            row = cr.fetchone()
            if row:
                copy_id = row[0]
                cr.execute(
                    sql.SQL("UPDATE hr_work_entry_type SET {}=%s WHERE id=%s").format(
                        sql.Identifier(LEAVE_TYPE_COPY_COLUMN)
                    ),
                    (leave_type_id, copy_id),
                )
            else:
                copy_code = f"{code}_{country_code}"
                suffix = 0
                while True:
                    cr.execute(
                        """
                        SELECT 1 FROM hr_work_entry_type
                        WHERE code=%s AND country_id=%s
                        """,
                        (copy_code, country_id),
                    )
                    if not cr.fetchone():
                        break
                    suffix += 1
                    copy_code = f"{code}_{country_code}_{suffix}"
                copy_id = _copy_row(
                    cr,
                    "hr_work_entry_type",
                    type_id,
                    {
                        "code": copy_code,
                        "country_id": country_id,
                        LEAVE_TYPE_COLUMN: None,
                        LEAVE_TYPE_COPY_COLUMN: leave_type_id,
                    },
                )
            openupgrade.message(
                cr,
                "hr_holidays",
                "hr_work_entry_type",
                "country_id",
                "Time type %s (country %s) takes the time off of the type %s without "
                "country for the companies of the country",
                copy_id,
                country_code,
                type_id,
            )
            params = {
                "type": type_id,
                "copy": copy_id,
                "companies": companies[country_id],
            }
            cr.execute(
                """
                UPDATE hr_leave SET work_entry_type_id=%(copy)s
                WHERE work_entry_type_id=%(type)s AND employee_id IN (
                    SELECT id FROM hr_employee WHERE company_id = ANY(%(companies)s)
                )
                """,
                params,
            )
            # allocations with a plan: a copy of the plan for the new type
            cr.execute(
                """
                SELECT DISTINCT accrual_plan_id FROM hr_leave_allocation
                WHERE work_entry_type_id=%(type)s AND accrual_plan_id IS NOT NULL
                    AND employee_id IN (
                        SELECT id FROM hr_employee WHERE company_id = ANY(%(companies)s)
                    )
                """,
                params,
            )
            for (plan_id,) in cr.fetchall():
                plan_copy_id = _copy_accrual_plan(cr, plan_id, copy_id)
                cr.execute(
                    """
                    UPDATE hr_leave_allocation SET accrual_plan_id=%(plan_copy)s
                    WHERE work_entry_type_id=%(type)s AND accrual_plan_id=%(plan)s
                        AND employee_id IN (
                            SELECT id FROM hr_employee
                            WHERE company_id = ANY(%(companies)s)
                        )
                    """,
                    dict(params, plan=plan_id, plan_copy=plan_copy_id),
                )
            cr.execute(
                """
                UPDATE hr_leave_allocation SET work_entry_type_id=%(copy)s
                WHERE work_entry_type_id=%(type)s AND employee_id IN (
                    SELECT id FROM hr_employee WHERE company_id = ANY(%(companies)s)
                )
                """,
                params,
            )


def fill_request_duration(env):
    """request_unit_half and request_unit_hours become request_duration"""
    openupgrade.add_columns(
        env, [("hr.leave", "request_duration", "selection", None, "hr_leave")]
    )
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE hr_leave SET request_duration=CASE
            WHEN request_date_from IS DISTINCT FROM request_date_to THEN 'full'
            WHEN request_unit_hours THEN 'specific'
            WHEN request_unit_half
                AND request_date_from_period = request_date_to_period
                THEN request_date_from_period
            ELSE 'full' END
        """,
    )


def fill_accrual_dates(env):
    """
    v19 lastcall (last accrual) is last_accrual in v20; v20 lastcall is the last
    accrual event of any kind, actual_lastcall in v19. The accrued amount since the
    carry-over and the days carried over keep their values
    """
    cr = env.cr
    openupgrade.copy_columns(cr, _copied_columns)
    openupgrade.add_columns(
        env,
        [
            (
                "hr.leave.allocation",
                "last_accrual",
                "date",
                None,
                "hr_leave_allocation",
            ),
            (
                "hr.leave.allocation",
                "yearly_accrued_days",
                "float",
                None,
                "hr_leave_allocation",
            ),
            (
                "hr.leave.allocation",
                "previous_carryover_number_of_days",
                "float",
                None,
                "hr_leave_allocation",
            ),
        ],
    )
    openupgrade.logged_query(
        cr,
        """
        UPDATE hr_leave_allocation SET
            last_accrual=lastcall,
            lastcall=COALESCE(actual_lastcall, lastcall),
            yearly_accrued_days=COALESCE(yearly_accrued_amount, 0),
            previous_carryover_number_of_days=COALESCE(expiring_carryover_days, 0)
        """,
    )
    # v20 has no allocation type, an allocation with a plan accrues
    openupgrade.logged_query(
        cr,
        """
        UPDATE hr_leave_allocation SET accrual_plan_id=NULL
        WHERE allocation_type='regular' AND accrual_plan_id IS NOT NULL
        """,
    )


def adopt_types_with_same_code(env):
    """
    The work entry types of hr_holidays' data that don't exist yet and have the code
    and country of an existing type become that type, as in hr_work_entry
    """
    cr = env.cr
    with file_open("hr_holidays/data/hr_work_entry_type_data.xml", "rb") as data_file:
        tree = etree.parse(data_file)
    for record in tree.xpath("//record[@model='hr.work.entry.type']"):
        xml_id = record.get("id")
        if "." not in xml_id:
            xml_id = f"hr_holidays.{xml_id}"
        record_module, name = xml_id.split(".", 1)
        code = record.xpath("string(field[@name='code'])").strip()
        if not code:
            continue
        cr.execute(
            "SELECT 1 FROM ir_model_data WHERE module=%s AND name=%s",
            (record_module, name),
        )
        if cr.fetchone():
            continue
        country_id = None
        country_ref = record.xpath("string(field[@name='country_id']/@ref)")
        if country_ref:
            country = env.ref(country_ref, raise_if_not_found=False)
            if not country:
                continue
            country_id = country.id
        cr.execute(
            """
            SELECT id FROM hr_work_entry_type
            WHERE code=%s AND country_id IS NOT DISTINCT FROM %s
            ORDER BY active DESC, id LIMIT 1
            """,
            (code, country_id),
        )
        row = cr.fetchone()
        if row:
            openupgrade.add_xmlid(
                cr, record_module, name, "hr.work.entry.type", row[0], noupdate=True
            )


def fill_resource_leaves(env):
    """
    The leaves of the resource calendar of the requests have the time type of the
    request in v20. In v19 it was the type linked to the leave type, which is not
    the type the leave type merged into (or none, without hr_work_entry_holidays).
    This is done after the requests moved to the types of the countries
    """
    openupgrade.add_columns(
        env,
        [
            (
                "resource.calendar.leaves",
                "work_entry_type_id",
                "many2one",
                None,
                "resource_calendar_leaves",
            )
        ],
    )
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE resource_calendar_leaves leaves
        SET work_entry_type_id=leave.work_entry_type_id
        FROM hr_leave leave
        WHERE leaves.holiday_id=leave.id AND leave.work_entry_type_id IS NOT NULL
            AND leaves.work_entry_type_id IS DISTINCT FROM leave.work_entry_type_id
        """,
    )


def rename_leave_type_references(env):
    """
    Saved filters and export templates: the fields to a leave type have a new name,
    and the ids of leave types in the domains become the ids of the work entry types
    that hold them (several, if a country got a copy)
    """
    cr = env.cr
    columns = [
        column
        for column in (LEAVE_TYPE_COLUMN, LEAVE_TYPE_COPY_COLUMN)
        if openupgrade.column_exists(cr, "hr_work_entry_type", column)
    ]
    types = {}
    for column in columns:
        cr.execute(
            sql.SQL(
                "SELECT {column}, id FROM hr_work_entry_type "
                "WHERE {column} IS NOT NULL ORDER BY id"
            ).format(column=sql.Identifier(column))
        )
        for leave_type_id, type_id in cr.fetchall():
            types.setdefault(leave_type_id, []).append(type_id)

    def new_ids(match):
        quote = match[1]
        operator = "in" if match[4] in ("=", "in") else "not in"
        ids = [
            type_id
            for leave_type_id in re.findall(r"\d+", match[5])
            for type_id in types.get(int(leave_type_id), [])
        ]
        return f"{quote}{match[2]}{quote}, {quote}{operator}{quote}, {ids}"

    for model, old_field, _new_field in _leave_type_references:
        pattern = re.compile(
            rf"""(['"])({old_field})\1\s*,\s*(['"])(=|!=|in|not in)\3\s*,\s*"""
            r"""(\d+|[\[(][\d\s,]*[\])])"""
        )
        cr.execute("SELECT id, domain FROM ir_filters WHERE model_id=%s", (model,))
        for filter_id, domain in cr.fetchall():
            new_domain = pattern.sub(new_ids, domain or "")
            if new_domain != (domain or ""):
                openupgrade.logged_query(
                    cr,
                    "UPDATE ir_filters SET domain=%s WHERE id=%s",
                    (new_domain, filter_id),
                )
    openupgrade.rename_field_references(env, _leave_type_references + _date_references)


@openupgrade.migrate()
def migrate(env, version):
    openupgrade.rename_fields(env, _field_renames)
    adopt_types_with_same_code(env)
    merge_leave_types(env)
    report_responsibles(env)
    fill_time_off_selectable(env)
    fill_work_entry_types(env)
    merge_references(env)
    fill_request_duration(env)
    fill_accrual_dates(env)
    accrual_plan_types(env)
    country_copies(env)
    fill_resource_leaves(env)
    rename_leave_type_references(env)
