# coding: utf-8
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import models, fields, api, _
import odoo.addons.decimal_precision as dp

import logging
_logger = logging.getLogger(__name__)


class StockPackageMove(models.TransientModel):
    _name = 'stock.package.move'
    _rec_name = 'package_id'
    _description = "Wizard model to move package into a quotation"

    package_id = fields.Many2one(
        'stock.quant.package',
        'Package',
        readonly=True,
        default=lambda self: self._context.get('default_package_id'),
        help='The package containing this quant')

    location_id = fields.Many2one(
        'stock.location', "Source Location",
        default=lambda self: self._context.get('default_location_id'),
        required=True, readonly=True)
    location_dest_id = fields.Many2one(
        'stock.location', "Destination Location",
        default=lambda self: self.env['stock.picking.type'].browse(self._context.get('default_picking_type_id')).default_location_dest_id,
        required=True)
    owner_id = fields.Many2one(
        'res.partner', 'Owner',
        help="Default Owner")

    @api.multi
    @api.onchange('location_dest_id')
    def onchange_location_dest_id(self):
        for package in self:
            package.owner_id = package.location_dest_id.partner_id.id

    def _get_default_picking_value(self):
        warehouse = self.location_id.get_warehouse()
        #warehouse = self.env['stock.warehouse'].browse([warehouse_id])
        #_logger.info("WAREHOUSE %s" % (warehouse))
        #warehouse = self.env['stock.warehouse'].search([('lot_stock_id', '=', self.location_id.id)], limit=1)
        return {
            'origin': self.package_id.child_ids and '(%s) %s' % (self.package_id.complete_name, '-'.join([x.name for x in self.package_id.child_ids])) or self.package_id.complete_name,
            'move_type': 'direct',
            'state': 'draft',
            'location_id': self.location_id.id,
            'location_dest_id': self.location_dest_id.id,
            'picking_type_id': warehouse.int_type_id.id,
            'picking_type_code': 'internal',
            'owner_id': self.owner_id.id,
        }

    def _move_package(self, picking, package_id):
        old_lines_ids = package_id.move_line_ids
        picking.move_lines = picking.with_context(
            dict(self._context, force_validate=False)).prepare_stock_move_line_package_data(picking.id, package_id,
                                                                                           location_id=self.location_id,
                                                                                           location_dest_id=self.location_dest_id)
        picking.action_confirm()
        for line in picking.move_line_ids:
            #line.write({'qty_done': line.product_uom_qty or line.ordered_qty, 'package_id': False,
            #            'result_package_id': package_id.id, 'owner_id': self.owner_id.id})
            line.write({'package_id': False,
                        'result_package_id': package_id.id, 'owner_id': self.owner_id.id})
        #picking.action_assign()

        # picking.with_context(dict(self._context, package_id=self.package_id.id))._put_in_pack()
        # picking.action_assign_owner()
        if picking.move_line_ids:
            old_lines_ids.write({'result_package_id': False, 'package_id': False})

    @api.multi
    def move_package(self):
        """ Move package, multiplied by quantity in piking line """
        stock_package_move_id = self._context['active_id']
        if not stock_package_move_id:
            return
        package_id = self.package_id
        picking_id = False
        picking_ids = []
        if package_id:
            if package_id.move_line_ids:
                picking = self.env['stock.picking'].create(self._get_default_picking_value())
                self._move_package(picking, package_id)
                picking_id = picking.id
                picking_ids.append(picking.id)
            if len(package_id.child_ids.ids) > 0:
                for package_id in self.package_id.child_ids:
                    picking = self.env['stock.picking'].create(self._get_default_picking_value())
                    self._move_package(picking, package_id)
                    picking_ids.append(picking.id)

            return self.package_id.with_context(dict(default_id=picking_id, default_ids=picking_ids)).action_move_pack()
        else:
            return {
                'type': 'ir.actions.act_window',
                'res_model': 'stock.package.move',
                'view_type': 'form',
                'view_mode': 'form',
                'res_id': self._context['active_id'],
                'target': 'new',
                }
