# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _

import logging
_logger = logging.getLogger(__name__)


class StockMove(models.Model):
    _inherit = "stock.move"

    def _get_data_stock_quant_package(self, operation):
        res = super(StockMove, self)._get_data_stock_quant_package(operation)
        res.update({
            'product_set_id': operation.product_set_id.id,
            'image': operation.product_set_id.image,
            'image_medium': operation.product_set_id.image_medium,
            'image_small': operation.product_set_id.image_small,
        })
        #_logger.info("NEW PACKAGE %s" % res)
        return res
