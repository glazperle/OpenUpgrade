# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade


def pos_payment_method_cash_machine(env):
    """
    In v19 the Cashmatic cash machine was an integration of its own
    (payment_method_type 'cashmatic'). In v20 it is the integration 'cash_machine'
    with the provider 'cashmatic'
    """
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE pos_payment_method
        SET payment_method_type='cash_machine', payment_provider='cashmatic'
        WHERE payment_method_type='cashmatic'
        """,
    )


@openupgrade.migrate()
def migrate(env, version):
    pos_payment_method_cash_machine(env)
