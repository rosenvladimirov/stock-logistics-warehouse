# coding: utf-8
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import models, fields, api, _

import logging
_logger = logging.getLogger(__name__)


class StockPickingImportMrp(models.TransientModel):
    _name = 'stock.picking.import.mrp'
    _rec_name = 'import_production_id'
    _description = 'Import mrp stock move in picking'
    _inherit = ['barcodes.barcode_events_mixin']

    import_production_name = fields.Char('From MRP Production', required=True)
    import_production_id = fields.Many2one('mrp.production', 'From MRP Production', ondelete='restrict')
    package_id = fields.Many2one('stock.quant.package', 'Package', help='The package containing this quant')

    def on_barcode_scanned(self, barcode):
        self.import_production_name = barcode

    @api.multi
    def import_picking(self):
        """ Add package, multiplied by quantity in piking line """
        packing_id = self._context['active_id']
        import_mrp = self.sudo().env['mrp.production'].search([('name', '=', self.import_production_name)])
        if not packing_id:
            return
        picking = self.env['stock.picking'].browse(packing_id)
        if picking:
            is_locked = picking.is_locked
            if picking.is_locked:
                picking.action_toggle_is_locked()
                picking.move_lines = picking.with_context(dict(self._context, force_validate=False)).prepare_stock_move_line_mrp_data(picking.id, import_mrp, self.package_id)
            if is_locked:
                picking.action_toggle_is_locked()
        else:
            return {
                'type': 'ir.actions.act_window',
                'res_model': 'stock.package.picking',
                'view_type': 'form',
                'view_mode': 'form',
                'res_id': self._context['active_id'],
                'target': 'new',
                }
