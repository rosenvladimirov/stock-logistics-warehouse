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
    _inherit = "wiz.stock.move.location"

    product_set_id = fields.Many2one(
        string='Product Set',
        comodel_name='product.set',
        ondelete='restrict')

    def _get_move_values(self, picking, lines):
        res = super(StockMoveLocationWizard, self)._get_move_values(picking, lines)
        res.update({
            "product_set_id": self.product_set_id and self.product_set_id.id or False,
        })
        return res

    def _get_stock_move_pset_lines_values(self):
        product_obj = self.env['product.product']
        set_lines = self.product_set_id.sudo().set_lines
        product_data = []
        for line in set_lines.sorted(lambda r: r.sequence):
            product_id = False
            #_logger.info("PRODUCT SET %s" % self._get_group_quants(line.product_id.id))
            for group in sorted(self._get_group_quants(line.product_id.id), key=lambda r: r['sum'], reverse=True):
                product = product_obj.browse(group.get("product_id")).exists()
                if product_id != product.id:
                    product_id = product.id
                else:
                    continue
                location_dest_id = \
                    self.destination_location_id.get_putaway_strategy(
                        product).id or self.destination_location_id.id
                #_logger.info("CALCUATE %s" % product)
                product_data.append({
                    'product_id': product.id,
                    'origin_location_id': self.origin_location_id.id,
                    'destination_location_id': location_dest_id,
                    'max_quantity': group.get("sum"),
                    'pset_move_quantity': line.quantity*self.quantity > group.get("sum") and group.get("sum") or line.quantity*self.quantity,
                    'product_set_id': line.product_set_id.id,
                    'package_id': group.get("package_id") or False,
                    # 'lot_id': group.get("lot_id") or False,
                    'product_uom_id': product.uom_id.id,
                    'move_location_wizard_id': self.id,
                    'custom': False,
                })
        return product_data

    @api.multi
    def _add_lines(self, line_model):
        self.ensure_one()
        pset_ids = self.stock_move_location_line_ids.mapped('product_set_id')
        if not self.stock_move_location_line_ids or (self.product_set_id and self.product_set_id.id not in pset_ids.ids):
            if self.product_set_id:
                for line_val in self._get_stock_move_pset_lines_values():
                    if line_val.get('max_quantity') <= 0:
                        continue
                    line = line_model.create(line_val)
                    line.onchange_product_id()
                self.product_set_id = False
            else:
                for line_val in self._get_stock_move_location_lines_values():
                    if line_val.get('max_quantity') <= 0:
                        continue
                    line = line_model.create(line_val)
                    line.onchange_product_id()

    @api.multi
    def _action_move_location(self, picking):
        if self.put_in_package and self.product_set_id:
            picking.action_split_pset_row()
        elif self.put_in_package and not self.product_set_id:
            super(StockMoveLocationWizard, self)._action_move_location(picking)

    def pset_lines(self):
        self.ensure_one()
        for line in self.stock_move_location_line_ids:
            line.move_quantity = line.pset_move_quantity
        return {
            "type": "ir.action.do_nothing",
        }
