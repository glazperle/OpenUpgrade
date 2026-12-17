# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade
from openupgradelib.openupgrade_merge_records import merge_records

# v20 drops the states of Bahrain from l10n_bh, base has them with ISO
# codes. v19 state (xmlid in l10n_bh) -> v20 state (xmlid in base)
_states = {
    "state_bh_1": "state_bh_13",
    "state_bh_3": "state_bh_15",
    "state_bh_4": "state_bh_17",
    "state_bh_5": "state_bh_14",
}


def merge_states(env):
    """
    Point every reference to a v19 state to the base state of the same name and
    delete the v19 state
    """
    for old_name, new_name in _states.items():
        old = env.ref(f"l10n_bh.{old_name}", raise_if_not_found=False)
        new = env.ref(f"base.{new_name}", raise_if_not_found=False)
        if not old or not new or old == new:
            continue
        merge_records(env, "res.country.state", [old.id], new.id, method="sql")
        openupgrade.logged_query(
            env.cr,
            """
            DELETE FROM ir_model_data
            WHERE module = %s AND name = %s AND model = 'res.country.state'
            """,
            ("l10n_bh", old_name),
        )


@openupgrade.migrate()
def migrate(env, version):
    merge_states(env)
