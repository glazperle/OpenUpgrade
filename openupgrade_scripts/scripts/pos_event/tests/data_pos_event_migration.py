env = locals().get("env")
question = env["event.question"].create(
    {"title": "OU20 pos_event question", "question_type": "text_box"}
)
event = env["event.event"].create(
    {
        "name": "OU20 pos_event event",
        "date_begin": "2030-01-01 08:00:00",
        "date_end": "2030-01-01 18:00:00",
        "question_ids": [(6, 0, question.ids)],
    }
)
env["event.registration"].create(
    [
        {
            "name": f"OU20 pos_event attendee {number}",
            "event_id": event.id,
            "registration_answer_ids": [
                (
                    0,
                    0,
                    {"question_id": question.id, "value_text_box": f"answer {number}"},
                )
            ],
        }
        for number in (1, 2)
    ]
)
env.cr.commit()
