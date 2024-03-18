# Copyright 2023 Rosen Vladimirov, BioPrint Ltd.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

{
    'name': 'Stock Location Consignment Owner',
    'summary': """
        Added fields for Consignment owner and address in stock location.""",
    'version': '16.0.1.0.0',
    'license': 'AGPL-3',
    'author': 'Rosen Vladimirov, BioPrint Ltd.,Odoo Community Association (OCA)',
    'website': 'https://github.com/OCA/stock-logistics-warehouse',
    'depends': [
        'base',
        'stock',
        'report_theme_sections',
        'report_accepted_delivery',
    ],
    'data': [
        'views/stock_location_views.xml',
        'views/res_partner_views.xml',
        'views/report_accepted_delivery.xml',
    ],
    'demo': [
    ],
}
