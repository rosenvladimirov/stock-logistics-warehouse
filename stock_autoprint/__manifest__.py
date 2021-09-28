# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.
{
    'name': 'Package manipulations',
    'version': '12.0.0.1',
    'category': 'Reporting',
    'summary': 'Package manipulations for spliting and moving and ...',
    'description': """

Added the ability to manage packaging, such as moving packages, filling, sending.
Ability to pack Large packages containing other packages, such as pallets, big bugs and more.
Added functionality for splitting quantities by packet or other principle.
Label support for packages printed by the glabel application has been added,
direct labels buttons have been added, and the ability to work with ranges of serial numbers has been added. 
Added the ability to add prefixes as intended for the product.
""",
    'author': 'Rosen Vladimirov, dXFactory Ltd.',
    'depends': ['stock', 'base', 'mrp', 'purchase'],
    'conflict': ['stock_quant_expand'],
    'data': [
            'security/ir.model.access.csv',
            'wizard/stock_package_add.xml',
            'wizard/stock_package_move.xml',
            'wizard/stock_package_picking.xml',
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
