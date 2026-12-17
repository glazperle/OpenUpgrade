# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade


@openupgrade.migrate()
def migrate(env, version):
    # v19 had one Wero method (code wero, a brand of iDEAL), which the
    # post-migration of payment gives this provider as payment_method_wero.
    # v20 calls it payment_method_wero_brand: without the rename, the module
    # data creates a second method with the same code for the provider.
    openupgrade.rename_xmlids(
        env.cr,
        [
            (
                "payment_stripe.payment_method_wero",
                "payment_stripe.payment_method_wero_brand",
            )
        ],
    )
