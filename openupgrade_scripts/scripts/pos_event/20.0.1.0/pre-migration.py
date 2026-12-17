# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade
from psycopg2 import sql


def fill_uuid(env):
    """
    The point of sale identifies registrations and their answers by uuid now.
    When Odoo creates the new column, it fills it with one default value for all
    existing records: give each record its own uuid instead
    """
    for model, table in (
        ("event.registration", "event_registration"),
        ("event.registration.answer", "event_registration_answer"),
    ):
        if not openupgrade.column_exists(env.cr, table, "uuid"):
            openupgrade.add_columns(env, [(model, "uuid", "char", None, table)])
        openupgrade.logged_query(
            env.cr,
            sql.SQL(
                "UPDATE {table} SET uuid = gen_random_uuid()::varchar "
                "WHERE uuid IS NULL"
            ).format(table=sql.Identifier(table)),
        )


@openupgrade.migrate()
def migrate(env, version):
    fill_uuid(env)
