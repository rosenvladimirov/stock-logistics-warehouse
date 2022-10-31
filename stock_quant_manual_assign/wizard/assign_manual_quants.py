# Copyright 2015 Mikel Arregi - AvanzOSC
# Copyright 2015 Oihane Crucelaegui - AvanzOSC
# Copyright 2018 Fanha Giang
# Copyright 2018 Tecnativa - Vicent Cubells
# Copyright 2018 Tecnativa - Pedro M. Baeza
# License AGPL-3 - See http://www.gnu.org/licenses/agpl-3.0.html

from odoo import _, api, fields, models
from odoo.addons import decimal_precision as dp
from odoo.exceptions import UserError
from odoo.tools.float_utils import float_compare

import logging
_logger = logging.getLogger(__name__)


class AssignManualQuants(models.TransientModel):
    _name = 'assign.manual.quants'

    @api.multi
    @api.constrains('quants_lines')
    def _check_qty(self):
        precision_digits = self.env[
            'decimal.precision'].precision_get('Product Unit of Measure')
        for record in self.filtered('quants_lines'):
            if float_compare(record.lines_qty, record.move_id.product_qty,
                             precision_digits=precision_digits) > 0:
                raise UserError(
                    _('Quantity is higher than the needed one.\n%s' %
                      record.move_id.product_id.display_name))

    @api.depends('move_id', 'quants_lines', 'quants_lines.qty')
    def _compute_qties(self):
        for record in self:
            record.lines_qty = sum(
                record.quants_lines.filtered('selected').mapped('qty')
            )
            record.move_qty = record.move_id.product_qty - record.lines_qty

    lines_qty = fields.Float(
        string='Reserved qty', compute='_compute_qties',
        digits=dp.get_precision('Product Unit of Measure'))
    move_qty = fields.Float(string='Remaining qty', compute='_compute_qties',
                            digits=dp.get_precision('Product Unit of Measure'))
    quants_lines = fields.One2many('assign.manual.quants.lines',
                                   'assign_wizard', string='Quants')
    #saved_lines = fields.One2many('assign.manual.quants.lines',
    #                               'assign_wizard', string='Quants')
    move_id = fields.Many2one(
        comodel_name='stock.move',
        string='Move',
    )
    move_location_id = fields.Many2one('stock.location', related="move_id.location_id")
    owner_id = fields.Many2one(comodel_name='res.partner', string='Owner', readonly=True, groups="stock.group_tracking_owner",)
    # product_set_id = fields.Many2one('product.set', string='Product Set', ondelete='restrict')
    use_package_id = fields.Many2one('stock.quant.package', string="Choice target package")
    used_package_ids = fields.One2many("stock.quant.package", compute="_compute_used_package_ids")

    filter_mode = fields.Integer()
    filter_location_id = fields.Many2one('stock.location', 'Choice location')
    filter_owner_id = fields.Many2one('res.partner', 'Choice The owner')
    filter_package_id = fields.Many2one('stock.quant.package', 'Choice package')

    @api.depends('move_id')
    def _compute_used_package_ids(self):
        for record in self:
            packages = record.move_id.move_line_ids.mapped("result_package_id")
            #_logger.info("PACKAGE %s:%s" % (packages, record.move_id))
            record.used_package_ids = packages

    @api.multi
    def assign_quants(self):
        move = self.move_id
        move._do_unreserve()
        for line in self.quants_lines:
            line._assign_quant_line()
        # Auto-fill all lines as done
        for ml in move.move_line_ids:
            ml.qty_done = ml.product_qty
            if self.use_package_id and not ml.result_package_id:
                ml.result_package_id = self.use_package_id
        move._recompute_state()
        move.mapped('picking_id')._compute_state()
        return {}

    @api.onchange('filter_owner_id','filter_package_id', 'filter_location_id')
    @api.depends('quants_lines')
    def _onchange_filters(self):
        filter_mode = 0
        domain = []

        if self.filter_owner_id and not self.filter_location_id and not self.filter_package_id:
            filter_mode = 1
        elif self.filter_owner_id and self.filter_location_id and not self.filter_package_id:
            filter_mode = 4
        elif self.filter_owner_id and self.filter_location_id and self.filter_package_id:
            filter_mode = 6

        if self.filter_location_id and not self.filter_owner_id and not self.filter_package_id:
            filter_mode = 2
            #_logger.info("FILTERS %s:%s" % (self.quants_lines, self.quants_lines.filtered(lambda r: r.location_id == self.filter_location_id)))
        elif self.filter_location_id and self.filter_owner_id and not self.filter_package_id:
            filter_mode = 4
        elif self.filter_location_id and self.filter_owner_id and self.filter_package_id:
            filter_mode = 6

        if self.filter_package_id and not self.filter_location_id and not self.filter_owner_id:
            filter_mode = 3
        if self.filter_package_id and self.filter_location_id and not self.filter_owner_id:
            filter_mode = 5
        if self.filter_package_id and self.filter_location_id and self.filter_owner_id:
            filter_mode = 6

        if filter_mode != self.filter_mode:
            self.filter_mode = filter_mode
            if filter_mode == 1:
                domain = [('owner_id', '=', self.filter_owner_id.id)]
            elif filter_mode == 2:
                domain = [('location_id', '=', self.filter_location_id.id)]
            elif filter_mode == 3:
                domain = [('package_id', '=', self.filter_package_id.id)]
            elif filter_mode == 4:
                domain = [('owner_id', '=', self.filter_owner_id.id), ('location_id', '=', self.filter_location_id.id)]
            elif filter_mode == 5:
                domain = [('location_id', '=', self.filter_location_id.id), ('package_id', '=', self.filter_package_id.id)]
            elif filter_mode == 6:
                domain = [('owner_id', '=', self.filter_owner_id.id), ('location_id', '=', self.filter_location_id.id), ('package_id', '=', self.filter_package_id.id)]
        return {'domain': {'quants_lines': domain}}

    @api.model
    def default_get(self, fields_list):
        res = super(AssignManualQuants, self).default_get(fields_list)
        if self.move_id:
            move = self.move_id
        elif self.env.context.get('sale_move_ids'):
            # _logger.info("LINES %s" % self.env.context['sale_move_ids'])
            move = self.env['stock.move'].browse([self.env.context['sale_move_ids']])
        else:
            move = self.env['stock.move'].browse(self.env.context['active_id'])
        domain = [
                ('location_id', 'child_of', move.location_id.id),
                ('product_id', '=', move.product_id.id),
                ('quantity', '>', 0),
            ]
        if self.filter_location_id:
            domain = [
                ('location_id', '=', self.filter_location_id.id),
                ('product_id', '=', move.product_id.id),
                ('quantity', '>', 0),
            ]
        if self.filter_owner_id:
            domain = [('owner_id', '=', self.filter_owner_id.id)] + domain
        if self.filter_package_id:
            domain = [('package_id', '=', self.filter_package_id.id)] + domain

        available_quants = self.env['stock.quant'].search(domain)
        quants_lines = []
        for quant in available_quants:
            line = {}
            line['quant_id'] = quant.id
            line['on_hand'] = quant.quantity
            line['location_id'] = quant.location_id.id
            line['lot_id'] = quant.lot_id.id
            line['package_id'] = quant.package_id.id
            line['owner_id'] = quant.owner_id.id
            line['selected'] = False
            move_lines = move.move_line_ids.filtered(
                lambda ml: (ml.location_id == quant.location_id and
                            ml.lot_id == quant.lot_id and
                            ml.owner_id == quant.owner_id and
                            ml.package_id == quant.package_id)
            )
            line['qty'] = sum(move_lines.mapped('ordered_qty'))
            line['selected'] = bool(line['qty'])
            line['reserved'] = quant.reserved_quantity - line['qty']
            quants_lines.append(line)
        res.update({
            'quants_lines': [(0, 0, x) for x in quants_lines],
            'move_id': move.id,
        })
        return res


class AssignManualQuantsLines(models.TransientModel):
    _name = 'assign.manual.quants.lines'
    _rec_name = 'quant_id'

    assign_wizard = fields.Many2one(
        comodel_name='assign.manual.quants', string='Move', required=True,
        ondelete='cascade')
    quant_id = fields.Many2one(
        comodel_name='stock.quant', string='Quant', required=True,
        ondelete='cascade', oldname='quant')
    location_id = fields.Many2one(
        comodel_name='stock.location',
        string='Location',
        related='quant_id.location_id',
        readonly=True,
        groups="stock.group_stock_multi_locations"
    )
    lot_id = fields.Many2one(
        comodel_name='stock.production.lot', string='Lot',
        related='quant_id.lot_id', readonly=True,
        groups="stock.group_production_lot")
    package_id = fields.Many2one(
        comodel_name='stock.quant.package', string='Package',
        related='quant_id.package_id', readonly=True,
        groups="stock.group_tracking_lot")
    owner_id = fields.Many2one(
        comodel_name='res.partner',
        string='Owner',
        related='quant_id.owner_id',
        readonly=True,
        groups="stock.group_tracking_owner",
    )

    # This is not correctly shown as related or computed, so we make it regular
    on_hand = fields.Float(
        readonly=True,
        string='On Hand',
        digits=dp.get_precision('Product Unit of Measure'),
    )
    reserved = fields.Float(
        string='Others Reserved',
        digits=dp.get_precision('Product Unit of Measure'))
    selected = fields.Boolean(string='Select')
    qty = fields.Float(
        string='QTY', digits=dp.get_precision('Product Unit of Measure'))

    @api.onchange('selected')
    def _onchange_selected(self):
        for record in self:
            if not record.selected:
                record.qty = 0
            elif not record.qty:
                # This takes current "snapshot" situation, so that we don't
                # have to compute each time if current reserved quantity is
                # for this current move. If other operations change available
                # quantity on quant, a constraint would be raised later on
                # validation.
                quant_qty = record.on_hand - record.reserved
                remaining_qty = record.assign_wizard.move_qty
                record.qty = min(quant_qty, remaining_qty)

    @api.multi
    @api.constrains('qty')
    def _check_qty(self):
        precision_digits = self.env[
            'decimal.precision'
        ].precision_get('Product Unit of Measure')
        for record in self.filtered('qty'):
            quant = record.quant_id
            move_lines = record.assign_wizard.move_id.move_line_ids.filtered(
                lambda ml: (ml.location_id == quant.location_id and
                            ml.lot_id == quant.lot_id)
            )
            reserved = (
                quant.reserved_quantity - sum(move_lines.mapped('ordered_qty'))
            )
            if float_compare(record.qty, record.quant_id.quantity - reserved,
                             precision_digits=precision_digits) > 0:
                names = '-'.join([x.display_name for x in move_lines.mapped('product_id')])
                raise UserError(
                    _('Selected line quantity is higher than the available '
                      'one. Maybe an operation with this product has been '
                      'done meanwhile or you have manually increased the '
                      'suggested value.\n%s' % names))

    def _assign_quant_line(self):
        self.ensure_one()
        quant = self.env['stock.quant']
        precision_digits = self.env[
            'decimal.precision'].precision_get('Product Unit of Measure')
        move = self.assign_wizard.move_id
        if float_compare(self.qty, 0.0, precision_digits=precision_digits) > 0:
            available_quantity = quant._get_available_quantity(
                move.product_id, self.location_id, lot_id=self.lot_id,
                package_id=self.package_id, owner_id=self.assign_wizard.owner_id and self.assign_wizard.owner_id or self.owner_id,
            )
            # _logger.info("QTY %s=%s:%s:%s:%s" % (available_quantity, move.product_id, self.lot_id, self.package_id, self.assign_wizard.owner_id and self.assign_wizard.owner_id or self.owner_id))
            if float_compare(available_quantity, 0.0, precision_digits=precision_digits) <= 0:
                return
            # move.product_id.clear_reservation_single(move, self.location_id, lot_id=self.lot_id,
            #                                          package_id=self.package_id,
            #                                          owner_id=self.assign_wizard.owner_id and self.assign_wizard.owner_id or self.owner_id)
            move._update_reserved_quantity(
                self.qty, available_quantity, self.location_id,
                lot_id=self.lot_id, package_id=self.package_id,
                owner_id=self.assign_wizard.owner_id and self.assign_wizard.owner_id or self.owner_id, strict=True
            )
