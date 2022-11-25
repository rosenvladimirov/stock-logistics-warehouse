# © 2020 Solvos Consultoría Informática (<http://www.solvos.es>)
# License AGPL-3 - See http://www.gnu.org/licenses/agpl-3.0.html
{
    "name": "Stock Locations with consumption type",
    "summary": "Use stock location like consumption for internal moves like repair of equipment or waybills",
    "author": "Odoo Community Association (OCA), Solvos",
    "license": "AGPL-3",
    "version": "11.0.1.0.0",
    "category": "Warehouse",
    "website": "https://github.com/OCA/maintenance",
    "depends": [
        "stock",
    ],
    "data": [
        "views/stock_warehouse_views.xml",
    ],
    "post_init_hook": "post_init_hook",
    'installable': True,
}
