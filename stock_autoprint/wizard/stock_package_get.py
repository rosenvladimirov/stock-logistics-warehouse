# coding: utf-8
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import models, fields, api
import odoo.addons.decimal_precision as dp

import logging
_logger = logging.getLogger(__name__)


class StockPackageGet(models.TransientModel):
    _name = 'stock.package.get'
    _rec_name = 'package_id'
    _description = "Wizard model to get from package into a quotation"

    package_id = fields.Many2one('stock.quant.package', 'Package', help='The package containing this quant')
    location_dest_id = fields.Many2one(
        'stock.location', "Destination Location",
        default=lambda self: self.env['stock.picking.type'].browse(self._context.get('default_picking_type_id')).default_location_dest_id,
        required=True)
    owner_id = fields.Many2one(
        'res.partner', 'Owner',
        help="Default Owner")
    quant_ids = fields.One2many('stock.quant', 'package_id', 'Bulk Content', readonly=True, default="_get_default_quant_ids")

    @api.multi
    def get_from_package(self):
        """ Get from package, multiplied by quantity in piking line """
        packing_id = self._context['active_id']
        if not packing_id:
            return
        picking = self.env['stock.picking'].browse(packing_id)
        if picking:
            picking.move_lines = picking.with_context(dict(self._context, force_validate=True)).prepare_stock_move_line_package_data(picking.id, self.package_id)
        else:
            return {
                'type': 'ir.actions.act_window',
                'res_model': 'stock.package.add',
                'view_type': 'form',
                'view_mode': 'form',
                'res_id': self._context['active_id'],
                'target': 'new',
                }
