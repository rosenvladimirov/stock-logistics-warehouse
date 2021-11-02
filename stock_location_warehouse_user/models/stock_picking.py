# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import models, fields, api, _

import logging
_logger = logging.getLogger(__name__)


class Picking(models.Model):
    _inherit = "stock.picking"

    user_id = fields.Many2one('res.users', string='Warehouseperson', index=True, track_visibility='onchange', default=lambda self: self.env.user)
    #partner_ordered_id = fields.Many2one('res.partner', string='Ordering', readonly=True,
    #                                    states={'draft': [('readonly', False)], 'waiting': [('readonly', False)], 'confirmed': [('readonly', False)]},
    #                                    help="Partner for current picking.")
    #consignment_use = fields.Boolean('Consignment')


    @api.multi
    def button_validate(self):
        for record in self:
            record.user_id = self.env.user
            message_follower_ids = record.message_follower_ids or []
            #_logger.info("Messages %s" % message_follower_ids)
            if record.user_id.partner_id.id not in [x.partner_id.id for x in message_follower_ids]:
                message_follower_ids += self.env['mail.followers']._add_follower_command(self._name, [], {record.user_id.partner_id.id: None}, {})[0]
                record.message_follower_ids = message_follower_ids
        return super(Picking, self).button_validate()

    @api.model
    def create(self, vals):
        if 'warehouse_id' in vals:
            warehouse = self.env['stock.warehouse'].browse([vals['warehouse_id']])
            if warehouse and warehouse.lot_stock_id.warehouse_user_id:
                vals['user_id'] = warehouse.lot_stock_id.warehouse_user_id.id
        return super(Picking, self).create(vals)
