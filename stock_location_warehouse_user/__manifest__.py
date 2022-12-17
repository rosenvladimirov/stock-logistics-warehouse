# Copyright 2021 Rosen Vladimirov, BioPrint Ltd.
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

{
    'name': 'Stock Location Warehouse User',
    'summary': """
        Added field for warehouse user in stock location and in picking to notify for ready stock moves.""",
    'version': '11.0.1.0.0',
    'license': 'AGPL-3',
    'author': 'Rosen Vladimirov, BioPrint Ltd.,Odoo Community Association (OCA)',
    'website': 'https://github.com/rosenvladimirov/stock-logistics-warehouse',
    'depends': [
        'stock',
        'sale_stock',
        'sale',
    ],
    'data': [
        'views/stock_picking_views.xml',
        'views/stock_location_views.xml',
    ],
    'demo': [
    ],
}
