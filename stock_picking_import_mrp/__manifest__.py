# Copyright 2021 Rosen Vladimirov, BioPrint Ltd.
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

{
    'name': 'Stock Picking Import Mrp',
    'summary': """
        Import move lines from manufacture order im picking lines.""",
    'version': '11.0.1.0.0',
    'license': 'AGPL-3',
    'author': 'Rosen Vladimirov, BioPrint Ltd.,Odoo Community Association (OCA)',
    'website': 'https://github.com/rosenvladimirov/stock-logistics-warehouse',
    'depends': [
        'barcodes',
        'stock',
        'mrp',
        'stock_packing_center',
        'stock_picking_buttons',
    ],
    'data': [
        'wizard/stock_import_move_mrp.xml',
        'views/stock_picking_views.xml',
    ],
    'demo': [
    ],
}
