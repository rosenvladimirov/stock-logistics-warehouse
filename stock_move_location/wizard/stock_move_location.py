# Copyright (C) 2011 Julius Network Solutions SARL <contact@julius.fr>
# Copyright 2018 Camptocamp SA
# Copyright 2019 Sergio Teruel - Tecnativa <sergio.teruel@tecnativa.com>
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl)

from odoo import api, fields, models, _
from odoo.fields import first
from odoo.exceptions import UserError
import odoo.addons.decimal_precision as dp

import logging
_logger = logging.getLogger(__name__)


class StockMoveLocationWizard(models.TransientModel):
    _name = "wiz.stock.move.location"

    @api.multi
    def _get_default_picking_type_id(self):
        company_id = self.env.context.get('company_id') or \
            self.env.user.company_id.id
        return self.env['stock.picking.type'].search(
            [('code', '=', 'internal'),
             ('warehouse_id.company_id', '=', company_id)], limit=1).id

    origin_location_disable = fields.Boolean(
        compute="_compute_readonly_locations",
        help="technical field to disable the edition of origin location."
    )
    origin_location_id = fields.Many2one(
        string='Origin Location',
        comodel_name='stock.location',
        required=True,
        domain=lambda self: self._get_locations_domain(),
    )
    destination_location_disable = fields.Boolean(
        compute="_compute_readonly_locations",
        help="technical field to disable the edition of destination location."
    )
    destination_location_id = fields.Many2one(
        string='Destination Location',
        comodel_name='stock.location',
        required=True,
        domain=lambda self: self._get_locations_domain(),
    )
    destination_owner_disable = fields.Boolean(
        compute="_compute_readonly_locations",
        help="technical field to disable the edition of destination owner."
    )
    owner_id = fields.Many2one('res.partner', 'Owner', help="Owner of the quants")
    picking_type_id = fields.Many2one(
        comodel_name='stock.picking.type',
        default=_get_default_picking_type_id,
    )
    stock_move_location_line_ids = fields.One2many(
        string="Move Location lines",
        comodel_name="wiz.stock.move.location.line",
        inverse_name="move_location_wizard_id",
    )
    picking_id = fields.Many2one(
        string="Connected Picking",
        comodel_name="stock.picking",
    )
    # moved in stock_move_location_product_set
    # product_set_id = fields.Many2one(
    #     string='Product Set',
    #     comodel_name='product.set',
    #     ondelete='restrict')
    quantity = fields.Float(string='PSet Quantity',
        digits=dp.get_precision('Product Unit of Measure'),
        default=1)
    edit_locations = fields.Boolean(string='Edit Locations',
                                    default=True)
    put_in_package = fields.Boolean(string='Put in package')
    force_move = fields.Boolean(string='Force move')

    @api.depends('edit_locations', 'force_move')
    def _compute_readonly_locations(self):
        for rec in self:
            rec.origin_location_disable = self.env.context.get(
                'origin_location_disable', False)
            if rec.force_move and rec.edit_locations:
                rec.origin_location_disable = False
            if not rec.edit_locations:
                if not rec.force_move:
                    rec.origin_location_disable = True
                rec.destination_location_disable = True
                rec.destination_owner_disable = True


    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        if self.env.context.get('active_model', False) != 'stock.quant':
            return res
        # Load data directly from quants
        quants = self.env['stock.quant'].browse(
            self.env.context.get('active_ids', False))
        res['stock_move_location_line_ids'] = [(0, 0, {
            'product_id': quant.product_id.id,
            'move_quantity': quant.quantity,
            'max_quantity': quant.quantity,
            'origin_location_id': quant.location_id.id,
            'lot_id': quant.lot_id.id,
            'owner_id': quant.owner_id.id,
            'product_uom_id': quant.product_uom_id.id,
            'custom': False,
        }) for quant in quants]
        res['origin_location_id'] = first(quants).location_id.id
        return res

    @api.onchange('origin_location_id')
    def _onchange_origin_location_id(self):
        if not self.env.context.get('origin_location_disable', False):
            self._clear_lines()
        if self.origin_location_id.partner_id and self.destination_location_id.partner_id:
            raise UserError(_('Product re-location is not allowed.\n'
                              'You should not initiate direct transfers between locations with different owners.\n'
                              'Please, first return the products to the main warehouse and then create a second '
                              'operation from the main warehouse to the final destination!'))
        if self.origin_location_id:
            warehouse_id = self.origin_location_id.get_warehouse().id
            picking_type_id = self.env['stock.picking.type'].search([
                ('code', '=', 'internal'), ('warehouse_id', '=', warehouse_id)
            ], limit=1).id
            if picking_type_id:
                self.picking_type_id = picking_type_id
        if self.origin_location_id.partner_id:
            self.owner_id = self.origin_location_id.partner_id
            res = {'domain': {'owner_id': [('id', '=', self.origin_location_id.partner_id.id)]}}
        else:
            res = {'domain': {'owner_id': []}}
        return res

    @api.onchange('destination_location_id')
    def _onchange_destination_location_id(self):
        if self.origin_location_id.partner_id and self.destination_location_id.partner_id:
            raise UserError(_('Product re-location is not allowed.\n'
                              'You should not initiate direct transfers between locations with different owners.\n'
                              'Please, first return the products to the main warehouse and then create a second '
                              'operation from the main warehouse to the final destination!'))
        if self.destination_location_id.partner_id:
            self.owner_id = self.destination_location_id.partner_id
            res = {'domain': {'owner_id': [('id', '=', self.destination_location_id.partner_id.id)]}}
        else:
            res = {'domain': {'owner_id': []}}
        for line in self.stock_move_location_line_ids:
            line.destination_location_id = self.destination_location_id
        return res

    @api.onchange('owner_id')
    def _onchange_owner_id(self):
        for line in self.stock_move_location_line_ids:
            line.owner_id = self.owner_id

    def _clear_lines(self):
        self.stock_move_location_line_ids = False

    def _get_locations_domain(self):
        return [('usage', '=', 'internal')]

    def _create_picking(self):
        return {
            'picking_type_id': self.picking_type_id.id,
            'location_id': self.origin_location_id.id,
            'location_dest_id': self.destination_location_id.id,
            'owner_id': self.owner_id.id,
        }

    @api.multi
    def group_lines(self):
        lines_grouped = {}
        for line in self.stock_move_location_line_ids:
            lines_grouped.setdefault(
                line.product_id.id,
                self.env["wiz.stock.move.location.line"].browse(),
            )
            lines_grouped[line.product_id.id] |= line
        return lines_grouped

    @api.multi
    def _create_moves(self, picking):
        self.ensure_one()
        groups = self.group_lines()
        moves = self.env["stock.move"]
        for lines in groups.values():
            move = self._create_move(picking, lines)
            moves |= move
        return moves

    def _get_move_values(self, picking, lines):
        # locations are same for the products
        location_from_id = lines[0].origin_location_id.id
        location_to_id = lines[0].destination_location_id.id
        product = lines[0].product_id
        product_uom_id = lines[0].product_uom_id.id
        qty = sum([x.move_quantity for x in lines])
        return {
            "name": product.display_name,
            "location_id": location_from_id,
            "location_dest_id": location_to_id,
            'owner_id': self.owner_id and self.owner_id.id or False,
            "product_id": product.id,
            "product_uom": product_uom_id,
            "product_uom_qty": qty,
            "picking_id": picking.id,
            # moved in stock_move_location_product_set
            # "product_set_id": self.product_set_id and self.product_set_id.id or False,
            "location_move": True,
        }

    @api.multi
    def _create_move(self, picking, lines):
        self.ensure_one()
        move = self.env["stock.move"].create(
            self._get_move_values(picking, lines),
        )
        for line in lines:
            line.create_move_lines(picking, move)
            move._update_reserved_quantity(
                line.move_quantity, line.max_quantity, line.origin_location_id,
                lot_id=line.lot_id, package_id=line.package_id,
                owner_id=line.owner_id and line.owner_id or line.owner_id, strict=True
            )
        return move

    @api.multi
    def _action_move_location(self, picking):
        self.ensure_one()
        picking._put_in_pack()

    @api.multi
    def action_move_location(self):
        self.ensure_one()
        if self.force_move:
            picking_values = self.with_context(dict(self._context, bypass_reservation_update=True))._create_picking()
            picking = self.env['stock.picking'].create(picking_values)
            self.with_context(dict(self._context, bypass_reservation_update=True))._create_moves(picking)
        else:
            picking_values = self._create_picking()
            picking = self.env['stock.picking'].create(picking_values)
            self._create_moves(picking)
        if not self.env.context.get("planned"):
            picking.button_validate()
        else:
            if self.force_move:
                picking.\
                    with_context(dict(self._context, bypass_reservation_update=True, block_putaway_strategy=True)).\
                    action_confirm()
                picking.\
                    with_context(dict(self._context, bypass_reservation_update=True, block_putaway_strategy=True)).\
                    action_assign()
            else:
                picking.action_confirm()
                picking.with_context(dict(self._context, block_putaway_strategy=True)).action_assign()
            # if self.put_in_package and self.product_set_id:
            #     picking.action_split_pset_row()
            # elif self.put_in_package and not self.product_set_id:
                # prepare for stock_move_location_product_set
                # picking._put_in_pack()
            if self.put_in_package and not self.product_set_id:
                self._action_move_location(picking)
        self.picking_id = picking
        return self._get_picking_action(picking.id)

    def _get_picking_action(self, pickinig_id):
        action = self.env.ref("stock.action_picking_tree_all").read()[0]
        form_view = self.env.ref("stock.view_picking_form").id
        action.update({
            "view_mode": "form",
            "views": [(form_view, "form")],
            "res_id": pickinig_id,
        })
        return action

    def _get_group_quants(self, product_id=False, package_id=False):
        location_id = self.origin_location_id.id
        company = self.env['res.company']._company_default_get(
            'stock.inventory',
        )
        # Using sql as search_group doesn't support aggregation functions
        # leading to overhead in queries to DB
        if product_id and not package_id:
            where = "WHERE product_id = %s AND location_id = %s AND company_id = %s"
            args = (product_id, location_id, company.id)
        elif product_id and package_id:
            where = "WHERE product_id = %s AND location_id = %s AND package_id = %s AND company_id = %s"
            args = (product_id, location_id, package_id, company.id)
        else:
            where = "WHERE location_id = %s AND company_id = %s"
            args = (location_id, company.id)
        group = " GROUP BY product_id, package_id, lot_id"
        query = """SELECT product_id, package_id, lot_id, SUM(quantity)
            FROM stock_quant """ + where + group + """ ORDER BY product_id, package_id DESC"""
        #_logger.info("SQL %s" % query % args)
        self.env.cr.execute(query, args)
        return self.env.cr.dictfetchall()

    def _get_stock_move_location_lines_values(self):
        product_obj = self.env['product.product']
        product_data = []
        for group in self._get_group_quants():
            product = product_obj.browse(group.get("product_id")).exists()
            # Apply the putaway strategy
            location_dest_id = \
                self.destination_location_id.get_putaway_strategy(
                    product).id or self.destination_location_id.id
            product_data.append({
                'product_id': product.id,
                'move_quantity': group.get("sum"),
                'max_quantity': group.get("sum"),
                'origin_location_id': self.origin_location_id.id,
                'destination_location_id': location_dest_id,
                'package_id': group.get("package_id") or False,
                # cursor returns None instead of False
                'lot_id': group.get("lot_id") or False,
                'product_uom_id': product.uom_id.id,
                'move_location_wizard_id': self.id,
                'custom': False,
            })
        return product_data

    # moved in stock_move_location_product_set
    # def _get_stock_move_pset_lines_values(self):
    #     product_obj = self.env['product.product']
    #     set_lines = self.product_set_id.sudo().set_lines
    #     product_data = []
    #     for line in set_lines.sorted(lambda r: r.sequence):
    #         product_id = False
    #         #_logger.info("PRODUCT SET %s" % self._get_group_quants(line.product_id.id))
    #         for group in sorted(self._get_group_quants(line.product_id.id), key=lambda r: r['sum'], reverse=True):
    #             product = product_obj.browse(group.get("product_id")).exists()
    #             if product_id != product.id:
    #                 product_id = product.id
    #             else:
    #                 continue
    #             location_dest_id = \
    #                 self.destination_location_id.get_putaway_strategy(
    #                     product).id or self.destination_location_id.id
    #             #_logger.info("CALCUATE %s" % product)
    #             product_data.append({
    #                 'product_id': product.id,
    #                 'origin_location_id': self.origin_location_id.id,
    #                 'destination_location_id': location_dest_id,
    #                 'max_quantity': group.get("sum"),
    #                 'pset_move_quantity': line.quantity*self.quantity > group.get("sum") and group.get("sum") or line.quantity*self.quantity,
    #                 'product_set_id': line.product_set_id.id,
    #                 'package_id': group.get("package_id") or False,
    #                 # 'lot_id': group.get("lot_id") or False,
    #                 'product_uom_id': product.uom_id.id,
    #                 'move_location_wizard_id': self.id,
    #                 'custom': False,
    #             })
    #     return product_data

    @api.multi
    def _add_lines(self, line_model):
        self.ensure_one()
        for line_val in self._get_stock_move_location_lines_values():
            if line_val.get('max_quantity') <= 0:
                continue
            line = line_model.create(line_val)
            line.onchange_product_id()

    @api.multi
    def add_lines(self):
        self.ensure_one()
        line_model = self.env["wiz.stock.move.location.line"]
        self._add_lines(line_model)
        return {
            "type": "ir.actions.do_nothing",
        }

        # moved in stock_move_location_product_set
        # pset_ids = self.stock_move_location_line_ids.mapped('product_set_id')
        #_logger.info("PSET %s:%s:%s" % (pset_ids, self.product_set_id, self.product_set_id.id not in pset_ids.ids))
        # if not self.stock_move_location_line_ids or (self.product_set_id and self.product_set_id.id not in pset_ids.ids):
        #     if self.product_set_id:
        #         for line_val in self._get_stock_move_pset_lines_values():
        #             if line_val.get('max_quantity') <= 0:
        #                 continue
        #             line = line_model.create(line_val)
        #             line.onchange_product_id()
        #         self.product_set_id = False
        #     else:
        #         for line_val in self._get_stock_move_location_lines_values():
        #             if line_val.get('max_quantity') <= 0:
        #                 continue
        #             line = line_model.create(line_val)
        #             line.onchange_product_id()


    def clear_lines(self):
        self._clear_lines()
        return {
            "type": "ir.action.do_nothing",
        }

    # moved in stock_move_location_product_set
    # def pset_lines(self):
    #     self.ensure_one()
    #     for line in self.stock_move_location_line_ids:
    #         line.move_quantity = line.pset_move_quantity
    #     return {
    #         "type": "ir.action.do_nothing",
    #     }
