# -*- coding: utf-8 -*-

from odoo import api, fields, models, _
from odoo.fields import first
from odoo.exceptions import UserError
import odoo.addons.decimal_precision as dp

import logging
_logger = logging.getLogger(__name__)


class StockMoveLocationWizard(models.TransientModel):
    _inherit = "wiz.stock.move.location"

    production_ids = fields.Many2many('mrp.production', string='Manufacture production')

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        if self._context.get('active_model') == 'mrp.production':
            production_ids = self.env['mrp.production'].browse(self._context['active_ids'])
            res['production_ids'] = [(6, False, production_ids.ids)]
        return res

    @api.onchange('production_ids')
    def _onchange_production_ids(self):
        for line in self.stock_move_location_line_ids:
            line.production_ids = self.production_ids

    def _create_picking(self):
        res = super(StockMoveLocationWizard, self)._create_picking()
        if self.production_ids:
            res.update({
                'production_ids': [(6, False, self.production_ids.ids)]
            })
        return res

    def _get_move_values(self, picking, lines):
        res = super(StockMoveLocationWizard, self)._get_move_values(picking, lines)
        if lines[0].production_ids:
            res.update({
                'production_ids': [(6, False, lines[0].production_ids.ids)]
            })
        return res


class StockMoveLocationWizardLine(models.TransientModel):
    _inherit = "wiz.stock.move.location.line"

    production_ids = fields.Many2many('mrp.production', string='Manufacture production')
