# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _


class Location(models.Model):
    _inherit = "stock.location"

    out_partner_id = fields.Many2one('res.partner',
                                     'Consignment owner',
                                     help='Owner of the location if on Consignment')
    out_address_partner_id = fields.Many2one('res.partner',
                                             'Consignment address',
                                             help='Address of the location if on Consignment')
