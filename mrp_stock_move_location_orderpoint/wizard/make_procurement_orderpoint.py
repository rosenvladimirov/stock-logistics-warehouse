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

    def _make_procurement(self, name, origin):
        if self._context.get('force_origins'):
            origin = "%s-%s" % (origin, ';'.join(self._context['force_origins']))
        if self._context.get('force_names'):
            name = "%s-%s" % (name, ';'.join(self._context['force_names']))
        return super(MakeProcurementOrderpoint, self)._make_procurement(name, origin)
