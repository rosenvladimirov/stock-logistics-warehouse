# © 2020 Solvos Consultoría Informática (<http://www.solvos.es>)
# License AGPL-3 - See http://www.gnu.org/licenses/agpl-3.0.html

import logging
from odoo import SUPERUSER_ID, api, _


def post_init_hook(cr, registry):
    logging.getLogger('odoo.addons.stock_warehouse_consumption').info(
        'Adding pending locations, sequences and pìcking types to '
        'current warehouses')

    env = api.Environment(cr, SUPERUSER_ID, {})
    PickingType = env["stock.picking.type"]
    for warehouse in env["stock.warehouse"].search([]):
        new_vals = {}
        sub_locations = {
            'wh_cons_loc_id': {
                'name': _('Consumptions'),
                'usage': 'inventory',
            },
        }
        for field_name, values in sub_locations.items():
            values['location_id'] = warehouse.view_location_id.id
            if warehouse.company_id:
                values['company_id'] = warehouse.company_id.id
            new_vals[field_name] = env['stock.location'].with_context(active_test=False).create(values).id
        warehouse.write(new_vals)
        # return picking type workaround for existing warehouses
        if "cons_type_id" in new_vals:
            PickingType.browse(new_vals["cons_type_id"]).write({
                "return_picking_type_id": warehouse.in_type_id.id})
