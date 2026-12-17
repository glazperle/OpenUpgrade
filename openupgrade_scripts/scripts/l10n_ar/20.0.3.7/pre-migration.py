# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade

# pylint: disable=odoo-addons-relative-import
from odoo.addons.openupgrade_scripts.latam_identification import (
    move_identification_types,
)

# v19 identification types of l10n_ar and their v20 additional identifier;
# it_cuit is the tax id and stays in vat. The provincial identity cards become
# AR_CI, v20 derives their ARCA code from the state of the partner.
_provincial_id_cards = {
    "it_CBA": "B",
    "it_CCat": "K",
    "it_CCor": "X",
    "it_CCorr": "W",
    "it_CIER": "E",
    "it_CIJ": "Y",
    "it_CIMen": "M",
    "it_CILR": "F",
    "it_CIS": "A",
    "it_CISJ": "J",
    "it_CISL": "D",
    "it_CISF": "S",
    "it_CISdE": "G",
    "it_CIT": "T",
    "it_CICha": "H",
    "it_CIChu": "U",
    "it_CIF": "P",
    "it_CIMis": "N",
    "it_CIN": "Q",
    "it_CILP": "L",
    "it_CIRN": "R",
    "it_CISC": "Z",
    "it_CITdF": "V",
}

_identification_types = {
    "it_dni": "AR_DNI",
    "it_CUIL": "AR_CUIL",
    "it_Sigd": "AR_SIGD",
    "it_CPF": "AR_CPF",
    "it_CDI": "AR_CDI",
    "it_LE": "AR_LE",
    "it_LC": "AR_LC",
    "it_ET": "AR_ET",
    "it_AN": "AR_AN",
    "it_CIBAR": "AR_CIBAR",
    "it_CdM": "AR_CDM",
    "it_UpApP": "AR_UPAPP",
    **{name: "AR_CI" for name in _provincial_id_cards},
}


def check_provincial_id_cards(env):
    """
    Log identity cards of a province other than the state of the partner: v20
    reports them with the code of the state
    """
    env.cr.execute(
        """
        SELECT count(*)
        FROM res_partner p
        JOIN ir_model_data imd
            ON imd.module = 'l10n_ar'
            AND imd.model = 'l10n_latam.identification.type'
            AND imd.res_id = p.l10n_latam_identification_type_id
        JOIN unnest(%(names)s::varchar[], %(codes)s::varchar[]) AS card(name, code)
            ON card.name = imd.name
        LEFT JOIN res_country_state st ON st.id = p.state_id
        LEFT JOIN res_country c ON c.id = st.country_id
        WHERE NULLIF(TRIM(p.vat), '') IS NOT NULL
            AND (c.code IS DISTINCT FROM 'AR' OR st.code IS DISTINCT FROM card.code)
        """,
        {
            "names": list(_provincial_id_cards),
            "codes": list(_provincial_id_cards.values()),
        },
    )
    count = env.cr.fetchone()[0]
    if count:
        openupgrade.logger.warning(
            "%s partners have a provincial identity card of another province than "
            "their state; v20 derives the ARCA code of the card (AR_CI) from the state",
            count,
        )


@openupgrade.migrate()
def migrate(env, version):
    if openupgrade.column_exists(
        env.cr, "res_partner", "l10n_latam_identification_type_id"
    ):
        check_provincial_id_cards(env)
    move_identification_types(env, "l10n_ar", _identification_types)
