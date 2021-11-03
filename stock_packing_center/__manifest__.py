# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.
{
    'name': 'Stock picking center',
    'version': '11.0.0.1',
    'category': 'Reporting',
    'summary': 'Stock picking center',
    'description': """
""",
    'author': 'Rosen Vladimirov',
    'depends': [
        'sale_product_set',
        'stock',
        'stock_picking_buttons',
        'report_glabels',
        'web_widget_many2many_tags_open',
        'sale_purchase_orders_buttons',
    ],
    'conflicts': ['stock_quant_expand'],
    'data': [
            'security/ir.model.access.csv',
            'wizard/stock_package_add.xml',
            'wizard/stock_package_move.xml',
            'wizard/stock_package_picking.xml',
            'wizard/stock_package_get.xml',
            'wizard/sale_order_package_add.xml',
            'views/product_template_view.xml',
            'views/stock_move_views.xml',
            'views/stock_production_lot_views.xml',
            'views/stock_picking_package_views.xml',
            'views/stock_picking_views.xml',
            'views/stock_quant_views.xml',
        ],
    'demo': [
             ],
    "license" : "AGPL-3",
    'installable': True,
}
