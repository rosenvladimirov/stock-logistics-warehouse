# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.
{
    'name': 'Stock picking center peoduct sets',
    'version': '11.0.0.1',
    'category': 'Reporting',
    'summary': 'Stock picking center reports product sets',
    'description': """
""",
    'author': 'Rosen Vladimirov',
    'depends': [
        'stock_packing_center',
        'sale_product_set',
        'sale_purchase_orders_buttons',
    ],
    'data': [
        'wizard/stock_package_from_set.xml',
        'views/stock_quant_views.xml',
        'views/sale_order.xml',
    ],
    'demo': [
             ],
    "license" : "AGPL-3",
    'installable': True,
}
