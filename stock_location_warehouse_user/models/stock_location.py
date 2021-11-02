# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _


class Location(models.Model):
    _inherit = "stock.location"

    warehouse_user_id = fields.Many2one('res.users', string='Warehouseperson', index=True, track_visibility='onchange', default=lambda self: self.env.user)
