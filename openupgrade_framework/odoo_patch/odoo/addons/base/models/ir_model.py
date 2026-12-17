# Copyright Odoo Community Association (OCA)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
import logging

from openupgradelib import openupgrade

from odoo import api, models

from odoo.addons.base.models.ir_model import (
    IrModel,
    IrModelData,
    IrModelFields,
    IrModelRelation,
)

from ....orm.models import OBSOLETE_RECORD

_logger = logging.getLogger(__name__)


def _drop_table(self):
    """Never drop tables"""
    for model in self:
        if self.env.get(model.model) is not None:
            openupgrade.message(
                self.env.cr,
                self.env.context.get("module", "Unknown"),
                False,
                False,
                "Not dropping the table or view of model %s",
                model.model,
            )


IrModel._drop_table = _drop_table


@api.ondelete(at_uninstall=False)
def _unlink_related_attachments(self):
    """Never delete attachments (incl. binary field data) of removed models"""
    for model in self:
        openupgrade.message(
            self.env.cr,
            self.env.context.get("module", "Unknown"),
            False,
            False,
            "Not deleting the attachments of model %s",
            model.model,
        )


IrModel._unlink_related_attachments = _unlink_related_attachments


def _drop_column(self):
    """Never drop columns"""
    for field in self:
        if field.name in models.MAGIC_COLUMNS:
            continue
        openupgrade.message(
            self.env.cr,
            self.env.context.get("module", "Unknown"),
            False,
            False,
            "Not dropping the column of field %s of model %s",
            field.name,
            field.model,
        )
        continue


IrModelFields._drop_column = _drop_column


def _module_data_uninstall(self):
    """Don't delete many2many relation tables. Only unlink the
    ir.model.relation record itself.
    """
    self.unlink()


IrModelRelation._module_data_uninstall = _module_data_uninstall


class _RecordKept(Exception):
    """The unlink of an obsolete record left it in place"""


@api.model
def _process_end_unlink_record(self, record):
    """
    When an obsolete record stays (the unlink patch keeps records that other data
    still points to, or an unlink check refused the deletion), undo what unlink
    overrides did already (such as deleting its messages), and set its external ids
    to noupdate, so that later updates of the module don't try to delete it again
    """
    try:
        with self.env.cr.savepoint():
            _process_end_unlink_record._original_method(
                self,
                record.with_context(
                    **{OBSOLETE_RECORD: (record._name, tuple(record.ids))}
                ),
            )
            if record.exists():
                raise _RecordKept()
    except _RecordKept:
        # the savepoint is rolled back
        _logger.info("Obsolete record %s kept", record)
    else:
        return
    data = self.search(
        [("model", "=", record._name), ("res_id", "in", record.ids)]
    ).filtered(lambda imd: not imd.noupdate)
    if data:
        data.write({"noupdate": True})
        _logger.info(
            "XML-ID %s changed to noupdate", ", ".join(data.mapped("complete_name"))
        )


_process_end_unlink_record._original_method = IrModelData._process_end_unlink_record
IrModelData._process_end_unlink_record = _process_end_unlink_record
