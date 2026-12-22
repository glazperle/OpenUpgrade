# Copyright 2026 Hunki Enterprises BV
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade, openupgrade_200

# (v19 code as PostgreSQL regex, v20 code) in the expressions of mail templates,
# with the leading dot so that other texts stay
_template_code = [
    # res.partner.bank
    (r"\.sanitized_acc_number\y", ".sanitized_account_number"),
    (r"\.acc_number\y", ".account_number"),
    (r"\.acc_holder_name\y", ".holder_name"),
    # ir.config_parameter, get_str returns the stored text or the default as well
    (r"\.get_param\(", ".get_str("),
]


def mail_template_code(env):
    """
    Update renamed fields and a removed method in mail templates. Templates written
    by users are never updated by the module data, they would fail only when sending
    """
    for column, column_type in [
        ("body_html", "jsonb"),
        ("subject", "jsonb"),
        ("email_from", "varchar"),
        ("email_to", "varchar"),
        ("email_cc", "varchar"),
        ("partner_to", "varchar"),
        ("reply_to", "varchar"),
        ("lang", "varchar"),
    ]:
        for old, new in _template_code:
            openupgrade.logged_query(
                env.cr,
                f"""
                UPDATE mail_template
                SET {column} = regexp_replace(
                    {column}::text, %(old)s, %(new)s, 'g'
                )::{column_type}
                WHERE {column}::text ~ %(old)s
                """,
                {"old": old, "new": new},
            )
    env["mail.template"].invalidate_model()


@openupgrade.migrate()
def migrate(env, version):
    openupgrade_200.migrate_qweb_fields(env, "mail.template", "body_html")
    mail_template_code(env)
