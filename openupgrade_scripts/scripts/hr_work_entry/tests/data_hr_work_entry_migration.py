env = locals().get("env")
env["hr.work.entry.type"].create(
    [
        # same code and country as the new generic public holiday type of v20
        {"name": "OU20 public holiday", "code": "006.00"},
        {"name": "OU20 absence", "code": "OU20ABS", "is_leave": True},
        {"name": "OU20 work", "code": "OU20WORK"},
    ]
)
# a code and a name changed by hand stay
env.ref("hr_work_entry.work_entry_type_overtime").code = "OU20OT"
env.ref("hr_work_entry.hr_work_entry_type_out_of_contract").name = "OU20 out"
# a translation of the name of a type whose name v20 changes
renamed_type = env.ref("hr_work_entry.l10n_be_work_entry_type_bank_holiday", False)
if renamed_type:
    env.cr.execute(
        """
        UPDATE hr_work_entry_type
        SET name = name || jsonb_build_object('fr_FR', 'OU20 translation')
        WHERE id = %s
        """,
        (renamed_type.id,),
    )
env.cr.commit()
