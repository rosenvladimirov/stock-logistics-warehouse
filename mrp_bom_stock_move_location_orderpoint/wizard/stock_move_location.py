# coding: utf-8
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _

import logging

_logger = logging.getLogger(__name__)


class BOMStockMoveLocationWizard(models.TransientModel):
    _inherit = "wiz.bom.stock.move.location"

    create_order_point = fields.Boolean('Create direct order point', default=True)

    @api.multi
    def action_move_location(self):
        res = super(BOMStockMoveLocationWizard, self).action_move_location()
        for record in self:
            if record.create_order_point:
                # products_qty = {}
                move_lines = record.picking_id.mapped('move_lines')
                # for line in move_lines:
                #     if not products_qty.get(line.product_id):
                #         products_qty[line.product_id] = 0.0
                #     products_qty[line.product_id] += line.product_uom_qty
                product_ids = move_lines.mapped('product_id')
                # _logger.info("action_move_location %s:%s" % (sale_order_id, product_ids))
                if record.picking_id:
                    order_template = self.env['stock.warehouse.orderpoint.template']. \
                        create_sale_order_auto_orderpoints(product_ids, stock_picking_id=record.picking_id)
                    order_template.auto_generate = False
                    # order_template.create_orderpoints(product_ids, products_qty=products_qty)
                    # order_template.active = False
        return res
