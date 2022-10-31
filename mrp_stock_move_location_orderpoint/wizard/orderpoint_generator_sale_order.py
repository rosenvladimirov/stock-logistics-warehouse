# Copyright 2012-2016 Camptocamp SA
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).

from odoo import _, api, fields, models

import logging

from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)


class OrderPointSaleGenerator(models.TransientModel):
    _name = 'stock.warehouse.sale.orderpoint.gen'
    _description = 'Order Point Generator base on Sale order'

    sale_order_ids = fields.Many2many('sale.order', string='Sale orders')
    analytic_account_id = fields.Many2one('account.analytic.account', 'Analytic Account')
    populate = fields.Boolean('Populate')
    by_pickings = fields.Boolean('Only by pickings', default=True)

    @api.model
    def default_get(self, fields_list):
        res = super(OrderPointSaleGenerator, self).default_get(fields_list)
        if self._context.get('active_model') == 'sale.order' and self._context.get('active_ids'):
            sales = self.env[self._context['active_model']].browse(self._context['active_ids'])
            res.update({
                'sale_order_ids': [(6, False, sales.ids)],
            })
        return res

    @api.multi
    def action_configure(self):
        """Action to retrieve wizard data and launch creation of items."""
        self.ensure_one()
        # force_origins = [x.name for x in self.sale_order_ids]
        # domain = [('sale_order_id', 'in', self.sale_order_ids.ids)]
        # if self.by_pickings:
        #     domain += [('stock_picking_id', '!=', False)]
            # res = self.env['stock.warehouse.orderpoint.template']. \
            #     search([('sale_order_id', 'in', self.sale_order_ids.ids),
            #             ('stock_picking_id', '!=', False)])
            # picking_ids = res.mapped('stock_picking_id')
            # _logger.info("PICKINGS %s" % picking_ids.ids)
            # wzr_picking_orderpoint_id = self.env['picking.warehouse.orderpoint.gen'].create({
            #     'picking_ids': [(6, False, picking_ids.ids)],
            #     'populate': self.populate,
            # })
            # return wzr_picking_orderpoint_id.\
            #     with_context(dict(self._context, external_force_origins=force_origins)).action_configure()
        # else:
        if len(self.sale_order_ids.ids):
            force_origins = [x.name for x in self.sale_order_ids]
            domain = [('sale_order_id', 'in', self.sale_order_ids.ids)]
            if self.by_pickings:
                domain += [('stock_picking_id', '!=', False)]
            res = self.env['stock.warehouse.orderpoint.template'].search(domain)
            orderpoints = self.env['stock.warehouse.orderpoint']
            if res:
                sale_order_id = False
                products_qty = {}
                products_ids = self.env['product.product']

                if len(self.sale_order_ids.ids) > 1:
                    sale_order_id = res.sorted(lambda r: r.sale_order_id)[0].sale_order_id

                for order_template in res.sorted(lambda r: r.sale_order_id):
                    move_lines = order_template.stock_picking_id.mapped('move_lines')
                    for line in move_lines:
                        if not products_qty.get(sale_order_id or order_template.sale_order_id):
                            products_qty[sale_order_id or order_template.sale_order_id] = {}
                        if not products_qty[sale_order_id or order_template.sale_order_id].get(line.product_id):
                            products_qty[sale_order_id or order_template.sale_order_id][line.product_id] = 0.0
                        products_qty[sale_order_id or order_template.sale_order_id][line.product_id] += \
                            line.product_uom_qty
                    order_template.active = False
                # _logger.info("PRODUCT QTY %s" % products_qty)
                for sale_order_id, lines in products_qty.items():
                    for product in lines.keys():
                        products_ids |= product
                    order_template_new = self.env['stock.warehouse.orderpoint.template']. \
                        create_sale_order_auto_orderpoints(products_ids, sale_order_id=sale_order_id)
                    if self.analytic_account_id and order_template_new.analytic_account_id != self.analytic_account_id:
                        order_template_new.analytic_account_id = self.analytic_account_id
                    if not order_template_new:
                        raise UserError(_('Do not have any pickings created fo this Sale Order' %
                                          sale_order_id.display_name))
                    if len(order_template_new.ids) > 1:
                        order_template_new = order_template_new[0]
                    order_template_new.auto_generate = False
                    orderpoints |= order_template_new.create_orderpoints(products_ids,
                                                                         products_qty=products_qty[sale_order_id])

                active_ids = self.env['stock.warehouse.orderpoint'].\
                    search([('sale_order_id', 'in', self.sale_order_ids.ids)])
                if self._context.get('external_force_origins'):
                    force_origins = self._context['external_force_origins']
                make_procurement_orderpoint = self.env['make.procurement.orderpoint'].\
                    with_context(dict(active_ids=active_ids.ids,
                                      active_model='stock.warehouse.orderpoint',
                                      force_recommended_qty=self.populate,
                                      force_origins=force_origins)).create({})
                make_procurement_orderpoint.make_procurement()
                active_ids.write({
                    'active': False,
                })
        return {'type': 'ir.actions.act_window_close'}
