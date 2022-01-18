# Copyright 2012-2016 Camptocamp SA
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).

from odoo import _, api, fields, models


class OrderPointVendorGenerator(models.TransientModel):
    _name = 'stock.warehouse.vendor.orderpoint.gen'
    _description = 'Order Point Generator base on Vendor'

    partner_ids = fields.Many2many('res.partner', string='Partner')
    auto_orderpoint_type = fields.Selection([
        ('none', _('Without auto order point')),
        ('vendor', _('By Vendor any day')),
        ('vedorweek', _('Be Vendor week plan')),
    ], string='Automatic Reordering by',
        default='vendor',
        help='* Without auto order point. Not generate Reordering Rules automatic on base forecast quantity.\n'
             '* Group auto order point by Vendor. The Reordering rules will be separate by vendor.\n'
             '* Group auto order point will by Vendor and day from week. The Reordering rules will be separate by '
             'vendor and day of week.')
    populate = fields.Boolean('Populate')
    default_partner_ids = fields.Many2many('res.partner', string='Only Vendors', compute="_compute_default_partner_ids")

    @api.multi
    def _compute_default_partner_ids(self):
        for record in self:
            record.default_partner_ids = self.env['product.supplierinfo'].mapped('name')

    @api.model
    def default_get(self, fields_list):
        res = super(OrderPointVendorGenerator, self).default_get(fields_list)
        if self._context.get('active_model') == 'product.supplierinfo' and self._context.get('active_ids'):
            vendors = self.env[self._context['active_model']].browse(self._context['active_ids'])
            res.update({
                'partner_ids': [(6, False, vendors.ids)],
                'default_partner_ids': [(6, False, self.env['product.supplierinfo'].mapped('name').ids)],
                'auto_orderpoint_type': 'vendor',
            })
        return res

    @api.multi
    def action_configure(self):
        """Action to retrieve wizard data and launch creation of items."""
        self.ensure_one()
        if len(self.partner_ids.ids):
            res = self.env['stock.warehouse.orderpoint.template'].\
                create_vendor_auto_orderpoints(vendors=self.partner_ids, auto_orderpoint_type=self.auto_orderpoint_type)
            if res and self.populate:
                for line in res:
                    line.create_orderpoints(line.auto_product_ids)
