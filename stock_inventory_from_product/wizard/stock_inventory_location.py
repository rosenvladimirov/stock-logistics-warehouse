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


class StockMoveInventoryWizard(models.TransientModel):
    _name = "wiz.stock.inventory.location"

    @api.multi
    def _get_default_picking_type_id(self):
        company_id = self.env.context.get('company_id') or \
            self.env.user.company_id.id
        return self.env['stock.picking.type'].search(
            [('code', '=', 'internal'),
             ('warehouse_id.company_id', '=', company_id)], limit=1).id

    inventory_id = fields.Many2one(
        string='Inventory',
        comodel_name='stock.inventory',
    )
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
    destination_owner_disable = fields.Boolean(
        compute="_compute_readonly_locations",
        help="technical field to disable the edition of destination owner."
    )
    owner_id = fields.Many2one('res.partner', 'Owner', help="Owner of the quants")
    stock_move_inventory_line_ids = fields.One2many(
        string="Move Location lines",
        comodel_name="wiz.stock.move.inventory.line",
        inverse_name="move_location_wizard_id",
    )
    edit_locations = fields.Boolean(string='Edit Locations',
                                    default=True)

    @api.depends('edit_locations')
    def _compute_readonly_locations(self):
        for rec in self:
            rec.origin_location_disable = self.env.context.get(
                'origin_location_disable', False)
            if not rec.edit_locations:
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
        res['stock_move_inventory_line_ids'] = [(0, 0, {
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

    @api.onchange('inventory_id')
    def _onchange_inventory_id(self):
        if self.inventory_id:
            self.origin_location_id = self.inventory_id.location_id

    @api.onchange('origin_location_id')
    def _onchange_origin_location_id(self):
        if not self.env.context.get('origin_location_disable', False):
            self._clear_lines()
        if self.origin_location_id.partner_id:
            self.owner_id = self.origin_location_id.partner_id
            res = {'domain': {'owner_id': [('id', '=', self.origin_location_id.partner_id.id)]}}
        else:
            res = {'domain': {'owner_id': []}}
        return res

    @api.onchange('owner_id')
    def _onchange_owner_id(self):
        for line in self.stock_move_inventory_line_ids:
            line.owner_id = self.owner_id

    def _clear_lines(self):
        self.stock_move_inventory_line_ids = False

    def _get_locations_domain(self):
        return [('usage', '=', 'internal')]

    def _create_inventory(self):
        return self.env['stock.inventory'].create({
            'name': "INV of %s" % self.origin_location_id.name,
            'location_id': self.origin_location_id.id,
            'filter': 'partial',
        })

    @api.multi
    def group_lines(self):
        lines_grouped = {}
        for line in self.stock_move_inventory_line_ids:
            lines_grouped.setdefault(
                line.product_id.id,
                self.env["wiz.stock.move.inventory.line"].browse(),
            )
            lines_grouped[line.product_id.id] |= line
        return lines_grouped

    @api.multi
    def _create_moves(self, inventory):
        self.ensure_one()
        groups = self.group_lines()
        for lines in groups.values():
            self._create_move(inventory, lines)

    @api.multi
    def _create_move(self, inventory, lines):
        self.ensure_one()
        for line in lines:
            line.create_move_lines(inventory)

    @api.multi
    def action_move_inventory(self):
        self.ensure_one()
        inventory = self.inventory_id
        if not inventory:
            inventory = self._create_inventory()
            inventory.action_start()
        self._create_moves(inventory)
        self.inventory_id = inventory.id
        return self._get_inventory_action(inventory.id)

    def _get_inventory_action(self, inventory_id):
        action = self.env.ref("stock.action_inventory_form").read()[0]
        form_view = self.env.ref("stock.view_inventory_form").id
        action.update({
            "view_mode": "form",
            "views": [(form_view, "form")],
            "res_id": inventory_id,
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

    def _get_stock_move_inventory_lines_values(self):
        product_obj = self.env['product.product']
        product_data = []
        for group in self._get_group_quants():
            product = product_obj.browse(group.get("product_id")).exists()
            product_data.append({
                'product_id': product.id,
                'move_quantity': group.get("sum"),
                'max_quantity': group.get("sum"),
                'origin_location_id': self.origin_location_id.id,
                'package_id': group.get("package_id") or False,
                # cursor returns None instead of False
                'lot_id': group.get("lot_id") or False,
                'product_uom_id': product.uom_id.id,
                'move_location_wizard_id': self.id,
                'custom': False,
            })
        return product_data

    def add_lines(self):
        self.ensure_one()
        line_model = self.env["wiz.stock.move.inventory.line"]
        for line_val in self._get_stock_move_inventory_lines_values():
            if line_val.get('max_quantity') <= 0:
                continue
            line = line_model.create(line_val)
            line.onchange_product_id()
        return {
            "type": "ir.actions.do_nothing",
        }

    def clear_lines(self):
        self._clear_lines()
        return {
            "type": "ir.action.do_nothing",
        }
