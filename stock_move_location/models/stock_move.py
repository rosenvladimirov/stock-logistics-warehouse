# Copyright 2019 Camptocamp SA
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl)

from odoo import api, fields, models
from odoo.exceptions import UserError


class StockMove(models.Model):
    _inherit = "stock.move"

    location_move = fields.Boolean(
        string="Part of move location",
        help="Whether this move is a part of stock_location moves",
    )

    @api.depends("location_move")
    def _compute_show_details_visible(self):
        super()._compute_show_details_visible()
        for move in self.filtered(lambda x: x.location_move):
            move.show_details_visible = True


class StockMoveLine(models.Model):
    _inherit = "stock.move.line"

    @api.onchange('lot_name', 'lot_id')
    def onchange_serial_number(self):
        res = super(StockMoveLine, self).onchange_serial_number()
        if self.lot_id:
            search_args = [
                ('location_id', '=', self.location_id.id),
                ('product_id', '=', self.product_id.id),
                ('lot_id', '=', self.lot_id.id)
            ]
            quants = self.env['stock.quant'].search(search_args)
            owners = quants.mapped('owner_id')
            if owners and self.lot_id:
                if len(owners.ids) > 1:
                    raise UserError("There is more than one lot/SN of consignment ...")
                self.owner_id = owners[0]
        return res
