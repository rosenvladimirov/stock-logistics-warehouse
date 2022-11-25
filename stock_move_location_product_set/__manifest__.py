# Copyright 2021 Rosen Vladimirov, BioPrint Ltd.
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

{
    'name': 'Stock Move Location Product Set',
    'summary': """
        Clues for sale product set""",
    'version': '11.0.1.0.0',
    'license': 'AGPL-3',
    'author': 'Rosen Vladimirov, BioPrint Ltd.,Odoo Community Association (OCA)',
    'website': 'https://github.com/rosenvladimirov/stock-logistics-warehouse',
    'depends': [
        'sale_product_set',
        'stock_move_location',
    ],
    'data': [
        'wizard/stock_move_location.xml',
    ],
    'demo': [
    ],
}
