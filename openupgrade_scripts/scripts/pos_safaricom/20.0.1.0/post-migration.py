# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade


def pos_payment_method_safaricom_numbers(env):
    """
    v19 kept the till number in business_short_code ('shortcode-tillnumber') and
    always used it as party B, as short code of the C2B URLs and in the QR codes,
    with the transaction type 'CustomerPayBillOnline' in test mode and
    'CustomerBuyGoodsOnline' otherwise. v20 has fields for the till and the
    paybill number, and takes the transaction type from the identifier type
    ('till' by default): methods in test mode use the paybill number
    """
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE pos_payment_method
        SET safaricom_till_number=split_part(business_short_code, '-', 2)
        WHERE business_short_code LIKE '%-%'
            AND COALESCE(safaricom_till_number, '') = ''
        """,
    )
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE pos_payment_method
        SET safaricom_identifier_type='paybill',
            safaricom_paybill_number=split_part(business_short_code, '-', 2)
        WHERE business_short_code LIKE '%-%'
            AND safaricom_test_mode
            AND COALESCE(safaricom_paybill_number, '') = ''
        """,
    )


@openupgrade.migrate()
def migrate(env, version):
    pos_payment_method_safaricom_numbers(env)
