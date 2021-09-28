# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.
{
    'name': 'Package manipulations app',
    'version': '12.0.0.1',
    'category': 'Reporting',
    'summary': 'Package manipulations app',
    'description': """
Added the ability to manage packaging, such as moving packages, filling, sending. 
Ability to pack Large packages containing other packages, such as pallets, big bаgs and more.
""",
    'author': 'Rosen Vladimirov, dXFactory Ltd.',
    'depends': ['stock_autoprint'],
    'data': [
        'views/stock_autoprint_views.xml',
        ],
    'demo': [
             ],
    "license" : "AGPL-3",
    'installable': True,
    'application': True,
}
