# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import importlib.util
from pathlib import Path

from openupgradelib import openupgrade

from odoo.cli import upgrade_code


def _fa_to_material():
    """
    Odoo's mapping of Font Awesome icons to Material Symbols
    (odoo/upgrade_code/material_symbols_icons_mapping.py @20.0)
    """
    spec = importlib.util.spec_from_file_location(
        "openupgrade_onboarding_icons_mapping",
        Path(upgrade_code.ROOT) / "upgrade_code" / "material_symbols_icons_mapping.py",
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.FA_TO_MATERIAL


def onboarding_step_done_icon(env):
    """
    done_icon of a step is a Font Awesome class in v19 (default 'fa-star',
    addons/onboarding/models/onboarding_onboarding_step.py:22 @19.0) and a Material
    Symbols icon in v20 (default 'star', :22 @20.0), shown filled
    (addons/onboarding/views/onboarding_templates.xml:93-94 @20.0). The steps keep
    the stored value, as no data file sets it. Convert the classes with Odoo's
    mapping; an icon without counterpart gets the v20 default and is reported
    """
    mapping = _fa_to_material()
    env.cr.execute(
        "SELECT id, done_icon FROM onboarding_onboarding_step "
        "WHERE done_icon LIKE 'fa-%%'"
    )
    for step_id, icon in env.cr.fetchall():
        material = mapping.get(icon[3:])
        if not material:
            openupgrade.message(
                env.cr,
                "onboarding",
                "onboarding_onboarding_step",
                "done_icon",
                "Step %s: icon %s has no Material Symbols counterpart, set to 'star'",
                step_id,
                icon,
            )
        env.cr.execute(
            "UPDATE onboarding_onboarding_step SET done_icon=%s WHERE id=%s",
            (material[0] if material else "star", step_id),
        )


@openupgrade.migrate()
def migrate(env, version):
    onboarding_step_done_icon(env)
