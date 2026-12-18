# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from lxml import etree
from openupgradelib import openupgrade
from psycopg2.extras import Json

from odoo.tools import file_open

# the generic types got new xmlids in v20
_renamed_xmlids = [
    (
        "hr_work_entry.hr_work_entry_type_out_of_contract",
        "hr_work_entry.generic_hr_work_entry_type_out_of_contract",
    ),
    (
        "hr_work_entry.work_entry_type_attendance",
        "hr_work_entry.generic_work_entry_type_attendance",
    ),
    (
        "hr_work_entry.work_entry_type_compensatory",
        "hr_work_entry.generic_work_entry_type_compensatory",
    ),
    (
        "hr_work_entry.work_entry_type_home_working",
        "hr_work_entry.generic_work_entry_type_home_working",
    ),
    (
        "hr_work_entry.work_entry_type_leave",
        "hr_work_entry.generic_work_entry_type_leave",
    ),
    (
        "hr_work_entry.work_entry_type_legal_leave",
        "hr_work_entry.generic_work_entry_type_legal_leave",
    ),
    (
        "hr_work_entry.work_entry_type_overtime",
        "hr_work_entry.generic_work_entry_type_overtime",
    ),
    (
        "hr_work_entry.work_entry_type_sick_leave",
        "hr_work_entry.generic_work_entry_type_sick_leave",
    ),
    (
        "hr_work_entry.work_entry_type_unpaid_leave",
        "hr_work_entry.generic_work_entry_type_unpaid_leave",
    ),
]

# values of the renamed records that changed in v20: (v19 value, v20 value). As the
# xmlids changed, noupdate_changes.xml doesn't have them. Values changed by hand stay
_renamed_record_changes = {
    "generic_hr_work_entry_type_out_of_contract": {
        "code": ("OUT", "000.00"),
        "name": ("Out of Contract", "Out Of Contract"),
        "amount_rate": (1.0, 0.0),
    },
    "generic_work_entry_type_attendance": {
        "code": ("WORK100", "002.00"),
        "name": ("Attendance", "Work"),
    },
    "generic_work_entry_type_home_working": {
        "code": ("WORK110", "002.08"),
        "name": ("Home Working", "Work from home"),
        "count_as": ("absence", "working_time"),
    },
    "generic_work_entry_type_legal_leave": {
        "code": ("LEAVE120", "016.00"),
        "name": ("Paid Time Off", "Legal leave employee"),
    },
    "generic_work_entry_type_overtime": {
        "code": ("OVERTIME", "040.00"),
        "name": ("Overtime Hours", "Overtime hours non recoverable - 150%"),
    },
    "generic_work_entry_type_sick_leave": {
        "code": ("LEAVE110", "013.00"),
        "name": ("Sick Time Off", "Guaranteed monthly wage illness"),
    },
    "generic_work_entry_type_unpaid_leave": {
        "code": ("LEAVE90", "158.00"),
        "name": ("Unpaid", "Leave without pay"),
        "amount_rate": (1.0, 0.0),
    },
}

# code changes of noupdate_changes.xml: (v19 code, v20 code). They are applied here,
# guarded like the generic types, and left out by noupdate_changes-transformation.xml
_changed_codes = {
    "l10n_au_work_entry_type_overtime_pto": ("l10n_au_overtime_pto", "AU.OT.PH"),
    "l10n_au_work_entry_type_overtime_regular": ("l10n_au_overtime_regular", "AU.OT"),
    "l10n_au_work_entry_type_overtime_saturday": (
        "l10n_au_overtime_saturday",
        "AU.OT.SAT",
    ),
    "l10n_au_work_entry_type_overtime_saturday_pto": (
        "l10n_au_overtime_saturday_pto",
        "AU.OT.PH.SAT",
    ),
    "l10n_au_work_entry_type_overtime_sunday": ("l10n_au_overtime_sunday", "AU.OT.SUN"),
    "l10n_au_work_entry_type_overtime_sunday_pto": (
        "l10n_au_overtime_sunday_pto",
        "AU.OT.PH.SUN",
    ),
    "l10n_be_work_entry_type_bank_holiday": ("LEAVE500", "006.00"),
    "l10n_be_work_entry_type_breast_feeding": ("LEAVE290", "146.00"),
    "l10n_be_work_entry_type_credit_time": ("LEAVE300", "147.00"),
    "l10n_be_work_entry_type_economic_unemployment": ("LEAVE6665", "137.00"),
    "l10n_be_work_entry_type_european": ("LEAVE216", "142.20"),
    "l10n_be_work_entry_type_extra_legal": ("LEAVE213", "011.00"),
    "l10n_be_work_entry_type_flemish_training_time_off": ("LEAVE261", "024.04"),
    "l10n_be_work_entry_type_long_sick": ("LEAVE280", "123.00"),
    "l10n_be_work_entry_type_maternity": ("LEAVE210", "128.00"),
    "l10n_be_work_entry_type_medical_assistance": ("MEDIC01", "147.07"),
    "l10n_be_work_entry_type_parental_time_off": ("LEAVE301", "147.05"),
    "l10n_be_work_entry_type_partial_incapacity": ("LEAVE281", "122.04"),
    "l10n_be_work_entry_type_paternity_company": ("LEAVE220", "007.05"),
    "l10n_be_work_entry_type_paternity_legal": ("LEAVE230", "128.05"),
    "l10n_be_work_entry_type_phc": ("PHC1", "006.15"),
    "l10n_be_work_entry_type_recovery_additional": ("LEAVE295", "046.00"),
    "l10n_be_work_entry_type_small_unemployment": ("LEAVE205", "007.00"),
    "l10n_be_work_entry_type_solicitation_time_off": ("LEAVE600", "022.00"),
    "l10n_be_work_entry_type_strike": ("LEAVE251", "132.00"),
    "l10n_be_work_entry_type_training": ("LEAVE265", "020.00"),
    "l10n_be_work_entry_type_training_time_off": ("LEAVE260", "024.00"),
    "l10n_be_work_entry_type_unjustified_reason": ("LEAVE700", "155.00"),
    "l10n_be_work_entry_type_unpredictable": ("LEAVE250", "135.00"),
    "l10n_be_work_entry_type_youth_time_off": ("YOUNG01", "142.99"),
    "l10n_ch_work_entry_type_bank_holiday": ("CHPUBHOL", "006.00"),
    "l10n_hk_work_entry_type_public_holiday": ("HKLEAVE510", "006.00"),
    "l10n_id_work_entry_type_public_holiday": ("IDLEAVE140", "006.00"),
    "uae_public_holiday_entry_type": ("AEPUBLICH", "006.00"),
}


def fill_count_as(env):
    """is_leave is replaced by count_as"""
    openupgrade.add_columns(
        env,
        [("hr.work.entry.type", "count_as", "selection", None, "hr_work_entry_type")],
    )
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE hr_work_entry_type
        SET count_as = CASE WHEN is_leave THEN 'absence' ELSE 'working_time' END
        WHERE count_as IS NULL
        """,
    )


def _type_id(env, name):
    env.cr.execute(
        """
        SELECT res_id FROM ir_model_data
        WHERE module='hr_work_entry' AND name=%s AND model='hr.work.entry.type'
        """,
        (name,),
    )
    row = env.cr.fetchone()
    return row and row[0]


def _update_code(env, name, old, new):
    """
    Set the v20 code when the type still has the v19 one and no other type of the
    same country has the new code (v20 allows one type per code and country)
    """
    cr = env.cr
    type_id = _type_id(env, name)
    if not type_id:
        return
    cr.execute(
        """
        UPDATE hr_work_entry_type wet SET code=%(new)s
        WHERE wet.id=%(id)s AND wet.code=%(old)s AND NOT EXISTS (
            SELECT 1 FROM hr_work_entry_type other
            WHERE other.code=%(new)s AND other.id != wet.id
                AND other.country_id IS NOT DISTINCT FROM wet.country_id
        )
        RETURNING id
        """,
        {"id": type_id, "old": old, "new": new},
    )
    if not cr.fetchone():
        cr.execute("SELECT code FROM hr_work_entry_type WHERE id=%s", (type_id,))
        current = cr.fetchone()[0]
        if current != new:
            openupgrade.message(
                cr,
                "hr_work_entry",
                "hr_work_entry_type",
                "code",
                "Type hr_work_entry.%s keeps code %s: it was changed by hand or "
                "another type of the country has the v20 code %s",
                name,
                current,
                new,
            )


def update_renamed_records(env):
    cr = env.cr
    for name, changes in _renamed_record_changes.items():
        type_id = _type_id(env, name)
        if not type_id:
            continue
        for field, (old, new) in changes.items():
            if field == "code":
                _update_code(env, name, old, new)
            elif field == "name":
                # the translations come again from the module's terms
                openupgrade.logged_query(
                    cr,
                    """
                    UPDATE hr_work_entry_type SET name=%(new)s
                    WHERE id=%(id)s AND name->>'en_US'=%(old)s
                    """,
                    {"id": type_id, "old": old, "new": Json({"en_US": new})},
                )
            else:
                openupgrade.logged_query(
                    cr,
                    f"UPDATE hr_work_entry_type SET {field}=%(new)s "
                    f"WHERE id=%(id)s AND {field}=%(old)s",
                    {"id": type_id, "old": old, "new": new},
                )


def update_changed_codes(env):
    for name, (old, new) in _changed_codes.items():
        _update_code(env, name, old, new)


def adopt_types_with_same_code(env, module, filename):
    """
    v20 allows one type per code and country. A type of the data file that doesn't
    exist yet would collide with an existing type of the same code and country (a v19
    type whose data record is gone in v20, or one created by hand): that type becomes
    the data record instead of creating a duplicate
    """
    cr = env.cr
    with file_open(f"{module}/{filename}", "rb") as data_file:
        tree = etree.parse(data_file)
    for record in tree.xpath("//record[@model='hr.work.entry.type']"):
        xml_id = record.get("id")
        if "." not in xml_id:
            xml_id = f"{module}.{xml_id}"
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


@openupgrade.migrate()
def migrate(env, version):
    openupgrade.rename_xmlids(env.cr, _renamed_xmlids)
    fill_count_as(env)
    update_renamed_records(env)
    update_changed_codes(env)
    adopt_types_with_same_code(env, "hr_work_entry", "data/hr_work_entry_type_data.xml")
    # hr.work.entry is gone in v20, the table is kept: its foreign keys (restrict on
    # the employee, the version and the company) would prevent deleting them
    openupgrade.remove_tables_fks(env.cr, ["hr_work_entry"])
