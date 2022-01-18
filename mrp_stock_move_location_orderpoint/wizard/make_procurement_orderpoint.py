# coding: utf-8
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _


class MakeProcurementOrderpoint(models.TransientModel):
    _inherit = 'make.procurement.orderpoint'

    @api.model
    def _prepare_item(self, orderpoint):
        res = super(MakeProcurementOrderpoint, self)._prepare_item(orderpoint)
        if self._context.get('force_recommended_qty'):
            res['qty'] = max(orderpoint.product_min_qty, orderpoint.product_max_qty)
            res['qty_without_security'] = max(orderpoint.product_min_qty, orderpoint.product_max_qty)
        return res
