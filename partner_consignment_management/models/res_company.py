# -*- encoding: utf-8 -*-
##############################################################################
#
#    OpenERP, Open Source Management Solution
#    This module copyright (C) 2015 Savoir-faire Linux
#    (<http://www.savoirfairelinux.com>).
#
#    This program is free software: you can redistribute it and/or modify
#    it under the terms of the GNU Affero General Public License as
#    published by the Free Software Foundation, either version 3 of the
#    License, or (at your option) any later version.
#
#    This program is distributed in the hope that it will be useful,
#    but WITHOUT ANY WARRANTY; without even the implied warranty of
#    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#    GNU Affero General Public License for more details.
#
#    You should have received a copy of the GNU Affero General Public License
#    along with this program.  If not, see <http://www.gnu.org/licenses/>.
#
##############################################################################

from openerp import models, fields, api


class ResCompany(models.Model):
    _inherit = 'res.company'

    default_customer_consignment_location = fields.Many2one(
        'stock.location', 'Default Customer Consignment Location',
        default=lambda self: self.env.ref('stock.stock_location_customers_consignment'))

    default_supplier_consignment_location = fields.Many2one(
        'stock.location', 'Default Supplier Consignment Location',
        default=lambda self: self.env.ref('stock.stock_location_suppliers_consignment'))

    @api.multi
    def get_default_consignment_location(self, usage):
        "Return the company's default consignment location related to a usage type"
        self.ensure_one()

        return (
            self.default_customer_consignment_location if usage == 'customer' else
            self.default_supplier_consignment_location)
