# Copyright 2012-2016 Camptocamp SA
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).

from odoo import _, api, fields, models

import logging
_logger = logging.getLogger(__name__)


class PickingWarehouseGenerator(models.TransientModel):
    _name = 'picking.warehouse.orderpoint.gen'
    _description = 'Order Point Generator base on Stock Picking'

    picking_ids = fields.Many2many('stock.picking', string='Stock picking')
    analytic_account_id = fields.Many2one('account.analytic.account', 'Analytic Account')
    populate = fields.Boolean('Populate')

    @api.model
    def default_get(self, fields_list):
        res = super(PickingWarehouseGenerator, self).default_get(fields_list)
        if self._context.get('active_model') == 'stock.picking' and self._context.get('active_ids'):
            pickings = self.env[self._context['active_model']].browse(self._context['active_ids'])
            res.update({
                'picking_ids': [(6, False, pickings.ids)],
            })
        return res

    @api.multi
    def action_configure(self):
        self.ensure_one()
        picking_ids = self.picking_ids
        if self._context.get('picking_ids'):
            picking_ids = self.env['stock.picking'].browse(self._context['picking_ids'])
        if len(picking_ids.ids):
            res = self.env['stock.warehouse.orderpoint.template'].\
                search([('stock_picking_id', 'in', picking_ids.ids)])
            orderpoints = self.env['stock.warehouse.orderpoint']
            if res:
                products_qty = {}
                products_ids = self.env['product.product']
                for order_template in res.sorted(lambda r: r.stock_picking_id):
                    move_lines = order_template.stock_picking_id.mapped('move_lines')
                    for line in move_lines:
                        if not products_qty.get(order_template.stock_picking_id):
                            products_qty[order_template.stock_picking_id] = {}
                        if not products_qty[order_template.stock_picking_id].get(line.product_id):
                            products_qty[order_template.stock_picking_id][line.product_id] = 0.0
                        products_qty[order_template.stock_picking_id][line.product_id] += line.product_uom_qty
                    order_template.active = False
                # _logger.info("PRODUCT QTY %s" % products_qty)
                for stock_picking_id, lines in products_qty.items():
                    for product in lines.keys():
                        products_ids |= product
                    order_template_new = self.env['stock.warehouse.orderpoint.template']. \
                        create_sale_order_auto_orderpoints(products_ids, stock_picking_id=stock_picking_id)
                    order_template_new.auto_generate = False
                    if self.analytic_account_id and order_template_new.analytic_account_id != self.analytic_account_id:
                        order_template_new.analytic_account_id = self.analytic_account_id
                    orderpoints |= order_template_new.create_orderpoints(products_ids,
                                                                         products_qty=products_qty[stock_picking_id])
                force_origins = [x.name for x in picking_ids]
                if self._context.get('external_force_origins'):
                    force_origins = self._context['external_force_origins']
                active_ids = self.env['stock.warehouse.orderpoint'].\
                    search([('stock_picking_id', 'in', picking_ids.ids)])
                make_procurement_orderpoint = self.env['make.procurement.orderpoint'].\
                    with_context(dict(active_ids=active_ids.ids,
                                      active_model='stock.warehouse.orderpoint',
                                      force_recommended_qty=self.populate,
                                      force_origins=force_origins)).create({})
                make_procurement_orderpoint.make_procurement()
                active_ids.write({
                    'active': False,
                })
        return {'type': 'ir.actions.act_window_close'}
