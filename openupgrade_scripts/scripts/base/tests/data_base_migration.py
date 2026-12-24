import base64

env = locals().get("env")
base_test_model = env["ir.model"].create(
    {
        "name": "v19_base_test_model",
        "model": "x_v19_base_test_model",
    }
)
env["ir.model.access"].create(
    {
        "name": "allow read for all",
        "model_id": base_test_model.id,
        "perm_read": True,
    }
)
env["ir.model.access"].create(
    {
        "name": "allow u for portal user",
        "model_id": base_test_model.id,
        "group_id": env.ref("base.group_portal").id,
        "perm_write": True,
    }
)
env["ir.model.access"].create(
    {
        "name": "allow cu for backend user",
        "model_id": base_test_model.id,
        "group_id": env.ref("base.group_user").id,
        "perm_write": True,
        "perm_create": True,
    }
)
env["ir.model.access"].create(
    {
        "name": "allow d for admin",
        "model_id": base_test_model.id,
        "group_id": env.ref("base.group_system").id,
        "perm_unlink": True,
    }
)
env["ir.rule"].create(
    {
        "name": "restrict user group to own records",
        "model_id": base_test_model.id,
        "groups": [(6, 0, env.ref("base.group_user").ids)],
        "domain_force": "[('create_uid', '=', user.id)]",
    }
)
env["ir.rule"].create(
    {
        "name": "lift update restrictions for admin",
        "model_id": base_test_model.id,
        "groups": [(6, 0, env.ref("base.group_erp_manager").ids)],
        "domain_force": "[(1, '=', 1)]",
        "perm_create": False,
        "perm_read": False,
        "perm_write": True,
        "perm_unlink": False,
    }
)
env["ir.rule"].create(
    {
        "name": "lift delete/update restrictions for system",
        "model_id": base_test_model.id,
        "groups": [(6, 0, env.ref("base.group_system").ids)],
        "domain_force": "[(1, '=', 1)]",
        "perm_create": False,
        "perm_read": False,
        "perm_write": True,
        "perm_unlink": True,
    }
)
env["ir.rule"].create(
    {
        "name": "restrict portal group to own records",
        "model_id": base_test_model.id,
        "groups": [(6, 0, env.ref("base.group_portal").ids)],
        "domain_force": "[('create_uid', '=', user.id)]",
    }
)
env["ir.rule"].create(
    {
        "name": "restrict deleting to own records for all",
        "model_id": base_test_model.id,
        "perm_create": False,
        "perm_read": False,
        "perm_write": False,
        "perm_unlink": True,
        "domain_force": "[('create_uid', '=', user.id)]",
    }
)
rule_with_faulty_domain = env["ir.rule"].create(
    {
        "name": "rule with faulty domain",
        "model_id": base_test_model.id,
        "domain_force": "[('create_uid2', '=', user.id)]",
        "perm_create": False,
        "perm_read": False,
        "perm_write": False,
        "perm_unlink": True,
        "active": False,
    }
)
base_test_model2 = env["ir.model"].create(
    {
        "name": "v19_base_test_model2",
        "model": "x_v19_base_test_model2",
    }
)
env["ir.model.access"].create(
    {
        "name": "allow read for all",
        "model_id": base_test_model2.id,
        "perm_read": True,
    }
)
env.cr.execute(
    "UPDATE ir_rule SET active=TRUE WHERE id=%s", (rule_with_faulty_domain.id,)
)
# a custom group with manual model access, added to a rule provided by a module
custom_group = env["res.groups"].create(
    {
        "name": "OU20 custom group",
        "implied_ids": [(4, env.ref("base.group_user").id)],
    }
)
base_test_model3 = env["ir.model"].create(
    {
        "name": "v19_base_test_model3",
        "model": "x_v19_base_test_model3",
    }
)
env["ir.model.access"].create(
    {
        "name": "allow crud for custom group",
        "model_id": base_test_model3.id,
        "group_id": custom_group.id,
        "perm_read": True,
        "perm_write": True,
        "perm_create": True,
        "perm_unlink": True,
    }
)
module_rule = env["ir.rule"].create(
    {
        "name": "module rule: own records",
        "model_id": base_test_model3.id,
        "groups": [(6, 0, (env.ref("base.group_portal") | custom_group).ids)],
        "domain_force": "[('create_uid', '=', user.id)]",
    }
)
# a custom group implying the restricted one, with its own manual model access
custom_group_implying = env["res.groups"].create(
    {
        "name": "OU20 custom group implying",
        "implied_ids": [(4, custom_group.id)],
    }
)
env["ir.model.access"].create(
    {
        "name": "allow crud for custom group implying",
        "model_id": base_test_model3.id,
        "group_id": custom_group_implying.id,
        "perm_read": True,
        "perm_write": True,
        "perm_create": True,
        "perm_unlink": True,
    }
)
env["ir.model.data"].create(
    {
        "module": "base",
        "name": "ou20_test_module_rule_own_records",
        "model": "ir.rule",
        "res_id": module_rule.id,
        "noupdate": True,
    }
)
# groups added by hand to menus must stay when the dropped v19 groups are removed
hand_added_group = env["res.groups"].create({"name": "OU20 hand-added menu group"})
env.ref("base.ir_model_data_menu").group_ids = [(4, hand_added_group.id)]
env["ir.actions.client"].create(
    {
        "name": "Test action for params_store",
        "params": {"some": "value"},
        "tag": "some.tag",
    }
)
test_user = env["res.users"].create(
    {
        "name": "test user",
        "login": "test_user_v19",
    }
)
company_without_vat = env["res.partner"].create(
    {"name": "OU20 company without tax id", "is_company": True}
)
env["res.partner"].create(
    {"name": "OU20 contact of company", "parent_id": company_without_vat.id}
)
api_key = (
    env["res.users.apikeys"]
    .with_user(test_user)
    .sudo()
    ._generate(None, "OU20 key without scope", None)
)
env["ir.config_parameter"].set_param("openupgrade.test_api_key", api_key)
env["res.device.log"].create(
    {
        "session_identifier": "ou20_migration",
    }
)
env["res.partner.bank"].create(
    {
        "partner_id": env.ref("base.main_partner").id,
        "acc_number": "12345",
    }
)
# a report template of a module that is not updated (noupdate), and a view without
# xmlid inheriting from it, both with t-esc, which v20 qweb ignores
report_view = env["ir.ui.view"].create(
    {
        "name": "OU20 report template",
        "type": "qweb",
        "key": "base.ou20_report_template",
        "arch": '<t t-name="base.ou20_report_template">'
        '<div><span t-esc="doc.name"/></div></t>',
    }
)
env["ir.model.data"].create(
    {
        "module": "base",
        "name": "ou20_report_template",
        "model": "ir.ui.view",
        "res_id": report_view.id,
        "noupdate": True,
    }
)
env["ir.ui.view"].create(
    {
        "name": "OU20 report template extension",
        "type": "qweb",
        "inherit_id": report_view.id,
        "arch": '<xpath expr="//span[@t-esc]" position="after">'
        '<span t-esc="doc.ref"/></xpath>',
    }
)
# certificate and key of a mail server, v19 stores them as base64 in the columns
env["ir.mail_server"].create(
    {
        "name": "OU20 mail server",
        "smtp_host": "localhost",
        "smtp_authentication": "certificate",
        "smtp_encryption": "starttls",
        "smtp_ssl_certificate": base64.b64encode(
            b"-----BEGIN CERTIFICATE-----\nOU20\n-----END CERTIFICATE-----\n"
        ),
        "smtp_ssl_private_key": base64.b64encode(
            b"-----BEGIN PRIVATE KEY-----\nOU20\n-----END PRIVATE KEY-----\n"
        ),
    }
)
# two rates without company for the same currency and day (v19 allows it, the
# unique index of v20 doesn't)
env.cr.execute(
    """
    INSERT INTO res_currency_rate
        (name, rate, currency_id, company_id, create_date, write_date)
    VALUES
        ('2000-01-03', 1.1, %(currency)s, NULL,
         '2000-01-03 10:00', '2000-01-03 10:00'),
        ('2000-01-03', 1.2, %(currency)s, NULL,
         '2000-01-03 11:00', '2000-01-03 11:00')
    """,
    {"currency": env.ref("base.CHF").id},
)
env.cr.commit()
