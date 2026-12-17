# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade


def loyalty_history_settle_debt(env):
    """
    v20 links each consumption to the award it draws from; unlinked consumptions are
    debts that a later award covers first, oldest expiration first. Link the
    consumptions of v19 to the awards of v19 now (they never expire), so that a new
    expiring award does not cover them
    """
    cards = (
        env["loyalty.card"]
        .with_context(active_test=False)
        .search([("program_type", "=", "loyalty")])
    )
    env["loyalty.history"]._settle_outstanding_debt(cards)


@openupgrade.migrate()
def migrate(env, version):
    loyalty_history_settle_debt(env)
