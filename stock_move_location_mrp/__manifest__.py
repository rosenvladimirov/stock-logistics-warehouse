# Copyright 2022 Rosen Vladimirov, BioPrint Ltd.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

{
    'name': 'Stock Quant Manual Assign Move',
    'summary': """
        Clue betwen stock_quant_manual_assign and mrp_stock_move_location""",
    'version': '11.0.1.0.0',
    'license': 'AGPL-3',
    'author': 'Rosen Vladimirov, BioPrint Ltd.,Odoo Community Association (OCA)',
    'website': 'https://github.com/rosenvladimirov/stock-logistics-warehouse',
    'depends': [
        'stock_move_location',
        'mrp_stock_move_location',
        'mrp',
        'stock'
    ],
    'data': [
        'wizard/stock_move_location.xml',
    ],
    'demo': [
    ],
}
