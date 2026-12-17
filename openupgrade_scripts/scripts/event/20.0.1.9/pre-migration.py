# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade


def event_registration_event_begin_date(env):
    """
    event.registration#event_begin_date is stored in v20: fill it in SQL like the
    compute (start of the slot, else start of the event) instead of recomputing all
    registrations in the ORM
    """
    if openupgrade.column_exists(env.cr, "event_registration", "event_begin_date"):
        return
    openupgrade.add_columns(
        env,
        [("event.registration", "event_begin_date", "datetime", None)],
    )
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE event_registration
        SET event_begin_date=COALESCE(
            (
                SELECT event_slot.start_datetime FROM event_slot
                WHERE event_slot.id=event_registration.event_slot_id
            ),
            event_event.date_begin
        )
        FROM event_event
        WHERE event_event.id=event_registration.event_id
        """,
    )


@openupgrade.migrate()
def migrate(env, version):
    event_registration_event_begin_date(env)
