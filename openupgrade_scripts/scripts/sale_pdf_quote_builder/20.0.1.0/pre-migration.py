# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade


@openupgrade.migrate()
def migrate(env, version):
    # v19 'inside' marked the documents that can be put into the quotation pdf. v20
    # offers every pdf of the product for that and puts 'hidden' documents before the
    # quotation table, where v19 put 'inside' documents: map them to 'hidden', which
    # also keeps them out of the documents shared with the customer
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE product_document SET attached_on_sale='hidden'
        WHERE attached_on_sale='inside'
        """,
    )
