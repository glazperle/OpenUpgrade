env = locals().get("env")
event = env["event.event"].create(
    {
        "name": "OU20 slot event",
        "date_tz": "UTC",
        "date_begin": "2030-03-01 08:00:00",
        "date_end": "2030-03-05 18:00:00",
        "is_multi_slots": True,
        "event_slot_ids": [
            (0, 0, {"date": "2030-03-03", "start_hour": 10.0, "end_hour": 12.0})
        ],
    }
)
plain = env["event.event"].create(
    {
        "name": "OU20 plain event",
        "date_tz": "UTC",
        "date_begin": "2030-04-01 09:00:00",
        "date_end": "2030-04-01 17:00:00",
    }
)
env["event.registration"].create(
    [
        {
            "name": "OU20 slot attendee",
            "event_id": event.id,
            "event_slot_id": event.event_slot_ids.id,
        },
        {"name": "OU20 plain attendee", "event_id": plain.id},
    ]
)
env.cr.commit()
# templates written by hand that show the venue of the event
env["mail.template"].create(
    [
        {
            "name": "OU20 event venue",
            "model_id": env.ref("event.model_event_event").id,
            "subject": "{{ object.address_inline }}",
            "body_html": "<p><t t-out='object.address_inline'/></p>",
        },
        {
            "name": "OU20 registration venue",
            "model_id": env.ref("event.model_event_registration").id,
            "subject": "{{ object.event_id.address_inline }}",
            "body_html": "<p><t t-out='object.partner_id.contact_address_inline'/></p>",
        },
    ]
)
if "sms.template" in env:
    env["sms.template"].create(
        {
            "name": "OU20 registration venue",
            "model_id": env.ref("event.model_event_registration").id,
            "body": "See you at {{ object.event_id.address_inline }}",
        }
    )
env.cr.commit()
if "mailing.mailing" in env:
    env["mailing.mailing"].create(
        {
            "subject": "OU20 venue mailing",
            "mailing_model_id": env.ref("event.model_event_registration").id,
            "body_html": "<p><t t-out='object.event_id.address_inline'/></p>",
            "body_arch": "<p><t t-out='object.event_id.address_inline'/></p>",
        }
    )
env.cr.commit()
