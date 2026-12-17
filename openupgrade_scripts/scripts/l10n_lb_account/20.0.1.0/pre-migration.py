# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade
from openupgradelib.openupgrade_merge_records import merge_records

# v20 drops the states of Lebanon from l10n_lb_account, base has them with ISO
# codes. v19 state (xmlid in l10n_lb_account) -> v20 state (xmlid in base)
_states = {
    "state_lb_01": "state_lb_ak",
    "state_lb_02_ar": "state_lb_ak",
    "state_lb_03": "state_lb_bh",
    "state_lb_04_ar": "state_lb_bh",
    "state_lb_05": "state_lb_ba",
    "state_lb_06_ar": "state_lb_ba",
    "state_lb_07": "state_lb_bi",
    "state_lb_08_ar": "state_lb_bi",
    "state_lb_09": "state_lb_jl",
    "state_lb_10_ar": "state_lb_jl",
    "state_lb_11": "state_lb_as",
    "state_lb_12_ar": "state_lb_as",
    "state_lb_13": "state_lb_na",
    "state_lb_14_ar": "state_lb_na",
    "state_lb_15": "state_lb_ja",
    "state_lb_16_ar": "state_lb_ja",
}


def merge_states(env):
    """
    Point every reference to a v19 state to the base state of the same name and
    delete the v19 state
    """
    for old_name, new_name in _states.items():
        old = env.ref(f"l10n_lb_account.{old_name}", raise_if_not_found=False)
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
            ("l10n_lb_account", old_name),
        )


@openupgrade.migrate()
def migrate(env, version):
    merge_states(env)
