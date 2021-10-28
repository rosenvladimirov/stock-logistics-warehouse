# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.
from itertools import groupby
from odoo import api, fields, models, _


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    def _prepare_sale_order_line_package_data(self, vals, package, product, lines):
        if package.product_set_id:
            vals.update({'product_set_id': package.product_set_id.id})
        return vals
