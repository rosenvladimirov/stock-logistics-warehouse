# Part of Odoo. See LICENSE file for full copyright and licensing details.
from odoo import api, fields, models, _


class Partner(models.Model):
    _inherit = "res.partner"

    is_consignment = fields.Boolean('Consignment partner',
                                    help="Is this when give goods for consignment deals.")
    property_stock_consignment = fields.Many2one(
        'stock.location', string="Consignment Owner Location", company_dependent=True, check_company=True,
        domain="['|', ('company_id', '=', False), ('company_id', '=', allowed_company_ids[0])]",
        help="The stock location used as destination when sending goods "
             "to this contact when we talk about Consignment deal.")

    @api.depends('property_stock_consignment')
    @api.onchange('is_consignment')
    def _onchange_consignment(self):
        for record in self:
            if record.is_consignment:
                if not record.property_stock_consignment:
                    warehouse = self.env['stock.warehouse'].search([
                        ('company_id', '=', self.env.company.id)
                    ], limit=1)
                    location_id = self.env['stock.location'].create({
                        'name': record.with_context(**dict(self._context, lang='en_US')).name,
                        'usage': 'internal',
                        'location_id': warehouse.lot_stock_id.id,
                        'company_id': self.env.company.id,
                    })
                    record.property_stock_consignment = location_id
            else:
                if record.property_stock_consignment:
                    self.env['stock.location'].search([
                        ('id', '=', record.property_stock_consignment.id)
                    ]).unlink()
                    record.property_stock_consignment = False
