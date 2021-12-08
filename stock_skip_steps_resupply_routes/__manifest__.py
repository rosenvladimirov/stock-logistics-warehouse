# Copyright 2021 Rosen Vladimirov, BioPrint Ltd.
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

{
    'name': 'Stock Skip Steps Resupply Routes',
    'summary': """
        Skip 2 steps route and use one step when resupply warehouse""",
    'version': '11.0.1.0.0',
    'license': 'AGPL-3',
    'author': 'Rosen Vladimirov, BioPrint Ltd.,Odoo Community Association (OCA)',
    'website': 'https://github.com/rosenvladimirov/stock-logistics-warehouse',
    'depends': [
        'stock',
    ],
    'data': [
        'views/stock_warehouse_views.xml',
    ],
    'demo': [
    ],
}
