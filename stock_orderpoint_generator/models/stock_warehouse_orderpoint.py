# Copyright 2021-2022 Rosen Vladimirov, BioPrint Ltd.
# Copyright 2012-2016 Camptocamp SA
# Copyright 2019 Tecnativa
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).

from odoo import api, fields, models


class StockWarehouseOrderpoint(models.Model):
    _inherit = "stock.warehouse.orderpoint"

    sale_order_id = fields.Many2one('sale.order', 'Sale order')
    stock_picking_id = fields.Many2one('stock.picking', 'Stock picking')
    origin = fields.Char('Reference')