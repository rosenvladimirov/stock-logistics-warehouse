# Copyright (C) 2011 Julius Network Solutions SARL <contact@julius.fr>
# Copyright 2018 Camptocamp SA
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl)

from odoo import _, api, fields, models
from odoo.addons import decimal_precision as dp
from odoo.exceptions import ValidationError, UserError
from odoo.tools import float_compare

import logging
_logger = logging.getLogger(__name__)


class StockMoveLocationWizardLine(models.TransientModel):
    _inherit = "wiz.stock.move.location.line"

    product_set_id = fields.Many2one(
        string='Product Set',
        comodel_name='product.set',
        ondelete='restrict')

    @api.multi
    def _get_move_line_values(self, picking, move):
        self.ensure_one()
        res = super(StockMoveLocationWizardLine, self)._get_move_line_values(picking, move)
        res.update({
            "product_set_id": self.product_set_id.id,
        })
        return res

    @api.onchange('product_id', 'lot_id', 'package_id')
    def onchange_product_id(self):
        wiz = self.move_location_wizard_id
        if not self.product_set_id:
            self.product_set_id = wiz.product_set_id
        return super(StockMoveLocationWizardLine, self).onchange_product_id()
