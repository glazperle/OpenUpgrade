env = locals().get("env")
# nothing to prepare: the migration test checks standard data of the module
env.cr.commit()
# translations of texts that v20 changes, written directly as the language doesn't
# need to be installed
for xml_id in ("portal.portal_share_template",):
    env.cr.execute(
        """
        UPDATE ir_ui_view
        SET arch_db=COALESCE(arch_db, '{}'::jsonb)
            || jsonb_build_object('fr_FR', '<div>OU20 translation</div>')
        WHERE id=%s
        """,
        (env.ref(xml_id).id,),
    )
env.cr.commit()
