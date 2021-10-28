# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

import random
from odoo import api, fields, models, _
from odoo.tools.float_utils import float_compare, float_is_zero, float_round
from odoo.exceptions import UserError

import logging
_logger = logging.getLogger(__name__)


class StockMove(models.Model):
    _inherit = "stock.move"

    sourced_move_ids = fields.One2many('stock.move', 'origin_sourced_move_id', 'All fallowed moves', help='Optional: all fallowed moves created from source move')
    origin_sourced_move_id = fields.Many2one('stock.move', 'Origin fallow move', copy=False, help='Move that created the fallow move')

    def write(self, vals):
        res = super(StockMove, self).write(vals)
        #_logger.info("Write qty and put in package %s:%s" % (vals, self.product_id.product_tmpl_id.auto_packing))
        if 'move_line_ids' in vals:
            ctx = self._context.copy() or {}
            ctx.update(dict(force_package_create=True))
            self.picking_id.with_context(ctx)._put_in_pack()
        return res

    #def _action_done(self):
    #    moves_todo = super(StockMove, self)._action_done()
    #    for line in moves_todo.mapped('move_line_ids').filtered(lambda r: r.package_id):
    #        line.mapped('package_id').mapped('quant_ids').filtered(lambda r: r.product_id.id == line.product_id.id).write({'package_id': False})
    #    return moves_todo

    def _get_data_stock_quant_package(self, operation):
        return {'type': 'package',
                'color': random.choice([x for x in range(1,10)]),}


    def _update_reserved_quantity_split(self, need, available_quantity, location_id, vals, lot_id=None, package_id=None, owner_id=None, update=False, strict=True):
        """ Create or update move lines.
        """
        self.ensure_one()
        res = self.env['stock.move.line']
        if not lot_id:
            lot_id = self.env['stock.production.lot']
        if not package_id:
            package_id = self.env['stock.quant.package']
        if not owner_id:
            owner_id = self.env['res.partner']

        taken_quantity = min(available_quantity, need)

        # `taken_quantity` is in the quants unit of measure. There's a possibility that the move's
        # unit of measure won't be respected if we blindly reserve this quantity, a common usecase
        # is if the move's unit of measure's rounding does not allow fractional reservation. We chose
        # to convert `taken_quantity` to the move's unit of measure with a down rounding method and
        # then get it back in the quants unit of measure with an half-up rounding_method. This
        # way, we'll never reserve more than allowed. We do not apply this logic if
        # `available_quantity` is brought by a chained move line. In this case, `_prepare_move_line_vals`
        # will take care of changing the UOM to the UOM of the product.
        if not strict:
            taken_quantity_move_uom = self.product_id.uom_id._compute_quantity(taken_quantity, self.product_uom, rounding_method='DOWN')
            taken_quantity = self.product_uom._compute_quantity(taken_quantity_move_uom, self.product_id.uom_id, rounding_method='HALF-UP')

        quants = []

        if self.product_id.tracking == 'serial':
            rounding = self.env['decimal.precision'].precision_get('Product Unit of Measure')
            if float_compare(taken_quantity, int(taken_quantity), precision_digits=rounding) != 0:
                taken_quantity = 0

        if self.product_id.tracking == 'none' or update:
            vals.update(self._prepare_move_line_vals(quantity=taken_quantity))
            vals.update({'location_id': location_id and location_id.id or False,
                         'lot_id': lot_id and lot_id.id or False,
                         'result_package_id': package_id and package_id.id or False,
                         'owner_id': owner_id and owner_id.id or False,
                         })
            if not update:
                _logger.info("VALS %s" % vals)
                res |= self.env['stock.move.line'].create(vals)
            else:
                res |= self.env['stock.move.line'].write(vals)
            return res

        try:
            if not float_is_zero(taken_quantity, precision_rounding=self.product_id.uom_id.rounding):
                quants = self.env['stock.quant']._update_reserved_quantity(
                    self.product_id, location_id, taken_quantity, lot_id=lot_id,
                    package_id=package_id, owner_id=owner_id, strict=strict
                )
        except UserError:
            taken_quantity = 0

        # Find a candidate move line to update or create a new one.
        for reserved_quant, quantity in quants:
            if self.product_id.tracking == 'serial':
                for i in range(0, int(quantity)):
                    vals.update(self._prepare_move_line_vals(quantity=1, reserved_quant=reserved_quant))
                    res |= self.env['stock.move.line'].create(vals)
            else:
                vals.update(self._prepare_move_line_vals(quantity=quantity, reserved_quant=reserved_quant))
                res |= self.env['stock.move.line'].create(vals)
        return res

    def _split_move_line(self, start=0):
        ctx = self.env.context.copy()
        ctx.update(dict(force_split=True))
        operation_to_delete_ids = self.env['stock.move.line']

        for pick in self.picking_id.filtered(lambda p: p.state not in ('done', 'cancel')):
            operations = pick.move_line_ids.filtered(lambda o: o.qty_done > 0 and not o.split_line)
            taken_quantity = self.env['stock.move.line']
            #_logger.info("SPLIT INSIDE %s:%s::%s" % (operations, pick, operations.mapped('product_id')))
            if operations:
                for operation in operations:
                    done_to_keep = False
                    current_qty_done = 0.0
                    operation_to_delete_ids |= operation
                    total_qty_done = self.product_uom_qty - self.quantity_done
                    #_logger.info("QTY %s:%s" % (self.product_uom_qty, self.quantity_done))
                    if total_qty_done > 0:
                        lot_id = operation.split_lot_id
                        result_package_id = operation.result_package_id
                        owner_id = operation.owner_id
                        package_qty = operation.package_qty
                        qty_done = operation.qty_done
                        operation.write({'qty_done': 0.0, 'product_uom_qty': 0.0, 'lot_id': False, 'split_lot_id': False, 'ordered_qty': operation.ordered_qty - qty_done})
                        reserved_availability = self.reserved_availability
                        line_row = start
                        for line in range(0, package_qty):
                            line_row += 1
                            quantity_left_todo = float_round(
                                total_qty_done - current_qty_done,
                                precision_rounding=operation.product_uom_id.rounding,
                                rounding_method='UP')
                            if operation.product_id.product_tmpl_id.auto_packing and not operation.result_package_id:
                                vals = self._get_data_stock_quant_package(operation)
                                #_logger.info("NEW PACKAGE VALS %s" % vals)
                                package = self.env['stock.quant.package'].create(vals)
                                result_package_id = package
                            else:
                                result_package_id = False
                            operation.write({'result_package_id': False, 'sequence': line_row})
                            #_logger.info("DATA tot:%s::%s::%s::%s::%s::%s>%s" % (self.product_uom_qty - self.quantity_done, operation.product_id.name, operation.location_id, lot_id, result_package_id, owner_id, operation))
                            if float_compare(current_qty_done, total_qty_done, precision_rounding=operation.product_uom_id.rounding) >= 0:
                                if float_compare(current_qty_done, total_qty_done, precision_rounding=operation.product_uom_id.rounding) == 0:
                                    done_to_keep = done_to_keep or qty_done
                                    res = {
                                        'qty_done': qty_done,
                                        'split_line': True,
                                        'split_lot_id': False,
                                        'package_qty': 0.0,
                                        'sequence': operation.sequence,
                                        'ordered_qty': qty_done,
                                    }
                                    taken_quantity = self.with_context(ctx)._update_reserved_quantity_split(qty_done, done_to_keep, operation.location_id, res,
                                            lot_id=lot_id, package_id=result_package_id,
                                            owner_id=owner_id,
                                            strict=True,
                                        )

                                elif float_compare(current_qty_done, total_qty_done, precision_rounding=operation.product_uom_id.rounding) > 0:
                                    quantity = qty_done - (current_qty_done-total_qty_done)
                                    res = {
                                        'qty_done': quantity,
                                        'split_line': True,
                                        'split_lot_id': False,
                                        'package_qty': 0.0,
                                        'sequence': operation.sequence,
                                        'ordered_qty': quantity,
                                    }
                                    taken_quantity = self.with_context(ctx)._update_reserved_quantity_split(quantity, quantity, operation.location_id, res,
                                            lot_id=lot_id, package_id=result_package_id,
                                            owner_id=owner_id,
                                            strict=True
                                        )

                            else:
                                done_to_keep = done_to_keep or qty_done
                                res = {
                                    'qty_done': qty_done,
                                    'split_line': True,
                                    'split_lot_id': False,
                                    'package_qty': 0.0,
                                    'sequence': operation.sequence,
                                    'ordered_qty': qty_done,
                                }
                                taken_quantity = self.with_context(ctx)._update_reserved_quantity_split(qty_done, done_to_keep, operation.location_id, res,
                                        lot_id=lot_id, package_id=result_package_id,
                                        owner_id=owner_id,
                                        strict=True
                                    )

                            #_logger.info("NEW ROW %s=>%s:%s:%s:%s:seq=%s::%s == %s" % (operation.product_id.name, line + 1, quantity_left_todo, done_to_keep, qty_done, taken_quantity, current_qty_done, total_qty_done))
                            current_qty_done += qty_done
            else:
                raise UserError(_('Please process reserve some quantity!'))
        return self.move_line_ids - operation_to_delete_ids, operation_to_delete_ids

    def action_split_row(self):
        res = self._split_move_line()
        return {
                "type": "ir.actions.do_nothing",
                }


class ProcurementRule(models.Model):
    _inherit = 'procurement.rule'

    def _get_stock_move_values(self, product_id, product_qty, product_uom, location_id, name, origin, values, group_id):
        result = super(ProcurementRule, self)._get_stock_move_values(product_id, product_qty, product_uom, location_id, name, origin, values, group_id)
        if values.get('location_src_id', False):
            result['location_id'] = values['location_src_id']
        return result
