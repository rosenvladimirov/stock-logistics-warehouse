# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

import re
from itertools import groupby
from operator import itemgetter

from odoo import api, fields, models, _
from odoo.tools.float_utils import float_compare, float_is_zero, float_round

import logging

_logger = logging.getLogger(__name__)


class Picking(models.Model):
    _inherit = "stock.picking"

    def prepare_stock_move_line_mrp_data(self, picking_id, production, package=False, location_id=False,
                                         location_dest_id=False, quant_ids=False, owner_id=False, package_id=False,
                                         result_package_id=False):
        res = []
        res_stock_move_line = {}
        lot_obj = self.env['stock.production.lot']
        curr_picking = self.env['stock.picking'].browse([picking_id])
        for line in curr_picking.move_lines:
            res_stock_move_line[line.product_id] = []

        if package:
            curr_quant_ids = package.quant_ids.filtered(lambda r: quant_ids == False or r.id in quant_ids.ids)
        else:
            curr_quant_ids = production.finished_move_line_ids
        if not self._context.get('force_validate'):
            picking_type_lots = (self.picking_type_id.use_create_lots or self.picking_type_id.use_existing_lots)
            for quant in curr_quant_ids:
                if package:
                    qty = quant.quantity > 0.0 and quant.quantity or 0.0
                    package_id = package_id or quant.package_id.id
                else:
                    qty = quant.qty_done
                    package_id = False
                    result_package_id = quant.package_id.id
                if not res_stock_move_line.get(quant.product_id):
                    res_stock_move_line[quant.product_id] = []
                lot_id = False
                if quant._name == 'stock.quant' and quant.lot_id:
                    lot_id = lot_obj.search(
                        [('product_id', '=', quant.product_id.id), ('name', '=', quant.lot_id.name)])
                    if not lot_id:
                        lot_id = lot_obj.create({'name': quant.lot_id.name, 'product_id': quant.product_id.id,
                                                 'use_date': quant.lot_id.use_date})
                if quant._name == 'stock.move.line' and quant.lot_produced_id:
                    lot_id = lot_obj.search(
                        [('product_id', '=', quant.product_id.id), ('name', '=', quant.lot_produced_id.name)])
                    if not lot_id:
                        lot_id = lot_obj.create({'name': quant.lot_produced_id.name, 'product_id': quant.product_id.id,
                                                 'use_date': quant.lot_produced_id.use_date})
                ml_compared = curr_picking.move_line_ids.filtered(
                    lambda r: r.product_id.id == quant.product_id.id and r.ordered_qty == quant.qty_done)
                if ml_compared:
                    for ml in ml_compared.filtered(lambda r: r.move_id):
                        if ml.lot_produced_id:
                            res_stock_move_line[quant.product_id].append((1, ml.id, {'lot_id': ml.lot_produced_id.id,
                                                                                     'qty_done': ml.qty_done,
                                                                                     'move_id': ml.move_id.id}))
                        else:
                            res_stock_move_line[quant.product_id].append(
                                (1, ml.id, {'qty_done': ml.qty_done, 'move_id': ml.move_id.id}))
                else:
                    stock_move_line = self.env['stock.move.line'].new({
                        'picking_id': picking_id,
                        'product_id': quant.product_id.id,
                        'product_uom_id': quant.product_uom_id.id,
                        'lot_id': lot_id and lot_id.id or False,
                        'package_id': package_id,
                        'result_package_id': result_package_id,
                        'location_id': location_id and location_id.id or self.location_id.id,
                        'location_dest_id': location_dest_id and location_dest_id.id or self.location_dest_id.id,
                        'qty_done': (
                                                quant.product_id.tracking == 'none' and picking_type_lots) and qty or lot_id and qty or 0.0,
                        'owner_id': owner_id,
                        'ordered_qty': (
                                                   quant.product_id.tracking == 'none' and picking_type_lots) and qty or lot_id and qty or 0.0,
                        'date': fields.datetime.now(),
                        'product_set_id': 'product_set_id' in quant._fields and quant.product_set_id and quant.product_set_id.id or False or False,
                    })
                    res_stock_move_line[quant.product_id].append(
                        (0, 0, stock_move_line._convert_to_write(stock_move_line._cache)))

        for product, lines in groupby(curr_quant_ids, lambda l: l.product_id):
            if package:
                qty = sum([x.quantity for x in lines])
            else:
                qty = sum([x.qty_done for x in lines])
            mv = curr_picking.move_lines.filtered(lambda r: r.product_id.id == product.id)
            if mv:
                res.append((1, mv[-1].id, {'move_line_ids': res_stock_move_line[product]}))
            else:
                move = self.prepare_stock_move_package_data(picking_id, product, qty, package_id=package,
                                                            location_id=location_id, location_dest_id=location_dest_id)
                if res_stock_move_line.get(product, False):
                    move['move_line_ids'] = res_stock_move_line[product]
                res.append((0, 0, move._convert_to_write(move._cache)))
        return res
