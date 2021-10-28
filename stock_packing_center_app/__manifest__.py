# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.
{
    'name': 'Stock picking center',
    'version': '11.0.0.1',
    'category': 'Reporting',
    'summary': 'Auto print glabel reports app',
    'description': """
""",
    'author': 'Rosen Vladimirov',
    'depends': [
        'stock_packing_center'
    ],
    'data': [
        'views/stock_packing_center_views.xml',
        ],
    'demo': [
             ],
    "license" : "AGPL-3",
    'installable': True,
    'application': True,
}
