# Copyright 2022 Rosen Vladimirov, BioPrint Ltd.
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

{
    'name': 'Orderpoint generate by BOM Stock Move Location rules',
    'summary': """
        Clue between mrp_bom_stock_move_location and stock_orderpoint_generator and stock_orderpoint_manual_procurement""",
    'version': '11.0.1.0.0',
    'license': 'AGPL-3',
    'author': 'Rosen Vladimirov, BioPrint Ltd.,Odoo Community Association (OCA)',
    'website': 'https://github.com/rosenvladimirov/stock-logistics-warehouse',
    'depends': [
        'stock',
        'stock_orderpoint_generator',
        'stock_orderpoint_manual_procurement',
        'mrp_bom_stock_move_location',
        'mrp_stock_move_location_orderpoint',
        'multi_step_wizard',
    ],
    'data': [
        'wizard/stock_move_location.xml',
        'wizard/orderpoint_generator_stock_picking_view.xml',
    ],
    'demo': [
    ],
}
