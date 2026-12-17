env = locals().get("env")
journal = env["account.journal"].create(
    {"name": "OU20 peppol advanced journal", "code": "OU20A", "type": "general"}
)
env["account.move"].create(
    {
        "journal_id": journal.id,
        "move_type": "entry",
        "ref": "OU20 peppol advanced",
        "peppol_contract_document_reference": "OU20-CONTRACT",
        "peppol_accounting_cost": "OU20-COST",
        "peppol_originator_document_reference": "OU20-ORIGINATOR",
    }
)
env.cr.commit()
