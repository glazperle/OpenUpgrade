env = locals().get("env")
journal = env["account.journal"].create(
    {"name": "OU20 peppol journal", "code": "OU20P", "type": "general"}
)
# a move skipped by an older version, one waiting to be sent
states = ("skipped", "to_send")
moves = env["account.move"].create(
    [
        {
            "journal_id": journal.id,
            "move_type": "entry",
            "ref": f"OU20 peppol {state}",
        }
        for state in states
    ]
)
# store the computed values first, so that they cannot overwrite the states
env.flush_all()
for move, state in zip(moves, states, strict=True):
    env.cr.execute(
        "UPDATE account_move SET peppol_move_state = %s WHERE id = %s",
        (state, move.id),
    )
moves.invalidate_recordset(["peppol_move_state"])
env.cr.commit()
