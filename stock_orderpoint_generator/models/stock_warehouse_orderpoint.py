# Copyright 2021-2022 Rosen Vladimirov, BioPrint Ltd.
# Copyright 2012-2016 Camptocamp SA
# Copyright 2019 Tecnativa
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).

from odoo import api, fields, models


class StockWarehouseOrderpoint(models.Model):
    _inherit = "stock.warehouse.orderpoint"

    sale_order_id = fields.Many2one('sale.order', 'Sale order')
    analytic_account_id = fields.Many2one('account.analytic.account', 'Analytic Account')
    stock_picking_id = fields.Many2one('stock.picking', 'Stock picking')
    origin = fields.Char('Reference')

    @api.onchange('sale_order_id')
    @api.depends('analytic_account_id')
    def onchange_sale_order_id(self):
        for record in self:
            if record.sale_order_id and self.sale_order_id.analytic_account_id:
                record.analytic_account_id = self.sale_order_id.analytic_account_id

    def _prepare_procurement_values(self, product_qty, date=False, group=False):
        res = super(StockWarehouseOrderpoint, self)._prepare_procurement_values(product_qty, date=date, group=group)
        if self.analytic_account_id:
            res.update({
                'analytic_account_id': self.analytic_account_id.id,
            })
        return res
