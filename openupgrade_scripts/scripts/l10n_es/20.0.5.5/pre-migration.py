# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import csv
import os

from openupgradelib import openupgrade
from psycopg2 import sql

from odoo.modules import get_module_path

# v20 drops the charts of the Canary Islands; the common charts carry the IGIC
# taxes and l10n_es switches between IVA and IGIC by the state of the company.
# Shared with the end-migration.
_chart_templates = {
    "es_canary_assoc": "es_assec",
    "es_canary_full": "es_full",
    "es_canary_pymes": "es_pymes",
}

# l10n_es_edi_verifactu (v19) -> l10n_es (v20)
_special_vat_regimes = {
    "simplified": "simplified",
    "reagyp": "reagyp",
    "recargo": "equivalence_surcharge",
}


def res_company_chart_template(env):
    """
    Companies on a Canary chart get the common chart of the same kind in the
    end-migration. Until then their chart stays empty: Odoo's own migration 5.5
    of l10n_es (migrations/5.5) reloads the mainland taxes with mod349 tags for
    every company on an 'es%' chart, which the Canary charts don't have
    """
    cr = env.cr
    cr.execute(
        "SELECT 1 FROM res_company WHERE chart_template IN %s LIMIT 1",
        (tuple(_chart_templates),),
    )
    if not cr.fetchone():
        return
    openupgrade.copy_columns(cr, {"res_company": [("chart_template", None, None)]})
    openupgrade.logged_query(
        cr,
        "UPDATE res_company SET chart_template = NULL WHERE chart_template IN %s",
        (tuple(_chart_templates),),
    )


def res_company_special_vat_regime(env):
    """The special VAT regime moved from l10n_es_edi_verifactu to l10n_es"""
    openupgrade.add_columns(
        env,
        [
            (
                "res.company",
                "l10n_es_special_vat_regime",
                "selection",
                None,
                "res_company",
            )
        ],
    )
    if not openupgrade.column_exists(
        env.cr, "res_company", "l10n_es_edi_verifactu_special_vat_regime"
    ):
        return
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE res_company c
        SET l10n_es_special_vat_regime = map.new
        FROM unnest(%s::varchar[], %s::varchar[]) AS map(old, new)
        WHERE c.l10n_es_edi_verifactu_special_vat_regime = map.old
            AND c.l10n_es_special_vat_regime IS NULL
        """,
        (list(_special_vat_regimes), list(_special_vat_regimes.values())),
    )


def account_tax_applicability_and_regime(env):
    """
    l10n_es_applicability moved from l10n_es_edi_verifactu to l10n_es. Without
    Veri*Factu the taxes had none. The VAT regime code of taxes is new; its
    compute only clears invalid codes. Fill both from the tax templates of v20
    where empty, before the regime codes of the entries are computed
    """
    cr = env.cr
    openupgrade.add_columns(
        env,
        [
            ("account.tax", "l10n_es_applicability", "selection", None, "account_tax"),
            ("account.tax", "l10n_es_regime_code", "selection", None, "account_tax"),
        ],
    )
    openupgrade.update_module_moved_fields(
        cr,
        "account.tax",
        ["l10n_es_applicability"],
        "l10n_es_edi_verifactu",
        "l10n_es",
    )
    path = os.path.join(
        get_module_path("l10n_es"), "data", "template", "account.tax-es_common.csv"
    )
    with open(path, encoding="utf-8") as csv_file:
        rows = [row for row in csv.DictReader(csv_file) if row.get("id")]
    for column in ("l10n_es_applicability", "l10n_es_regime_code"):
        values = {row["id"]: row[column] for row in rows if row.get(column)}
        if not values:
            continue
        # the taxes of a chart have the xmlid account.<company id>_<template xmlid>
        openupgrade.logged_query(
            cr,
            sql.SQL(
                """
                UPDATE account_tax tax
                SET {column} = map.value
                FROM ir_model_data imd,
                    unnest(%s::varchar[], %s::varchar[]) AS map(name, value)
                WHERE imd.module = 'account'
                    AND imd.model = 'account.tax'
                    AND imd.res_id = tax.id
                    AND imd.name = tax.company_id || '_' || map.name
                    AND tax.{column} IS NULL
                """
            ).format(column=sql.Identifier(column)),
            (list(values), list(values.values())),
        )


@openupgrade.migrate()
def migrate(env, version):
    res_company_chart_template(env)
    res_company_special_vat_regime(env)
    account_tax_applicability_and_regime(env)
