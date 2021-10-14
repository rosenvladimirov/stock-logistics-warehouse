# © 2020 Solvos Consultoría Informática (<http://www.solvos.es>)
# License AGPL-3 - See http://www.gnu.org/licenses/agpl-3.0.html
from odoo import fields, models, _


class StockWarehouse(models.Model):
    _inherit = "stock.warehouse"

    wh_cons_loc_id = fields.Many2one(
        'stock.location',
        'Consumption Location',
        domain=[('usage', '=', 'inventory')])
    cons_type_id = fields.Many2one("stock.picking.type", "Consumption Type")

    def _update_name_and_code(self, new_name=False, new_code=False):
        for warehouse in self:
            sequence_data = warehouse._get_sequence_values()
            warehouse.cons_type_id.sequence_id.write(
                sequence_data['cons_type_id'])

    def create_sequences_and_picking_types(self):
        warehouse_data = super(StockWarehouse, self).create_sequences_and_picking_types()
        IrSequenceSudo = self.env['ir.sequence'].sudo()
        PickingType = self.env['stock.picking.type']
        sequence_data = self._get_sequence_values()

        # choose the next available color for the operation types of this warehouse
        all_used_colors = [res['color'] for res in PickingType.search_read([('warehouse_id', '!=', False), ('color', '!=', False)], ['color'], order='color')]
        available_colors = [zef for zef in range(0, 12) if zef not in all_used_colors]
        color = available_colors[0] if available_colors else 0

        max_sequence = PickingType.search_read([('sequence', '!=', False)], ['sequence'], limit=1, order='sequence desc')
        max_sequence = max_sequence and max_sequence[0]['sequence'] or 0
        create_data = {
            'cons_type_id': {
                'name': _('Consumption'),
                'code': 'outgoing',
                'use_create_lots': False,
                'use_existing_lots': True,
                'default_location_src_id': self.lot_stock_id.id,
                'default_location_dest_id': self.wh_cons_loc_id.id,
                'sequence': max_sequence + 1,
                'barcode': self.code.replace(" ", "").upper() + "-CONS",
            }
        }
        input_loc, output_loc = self._get_input_output_locations(self.reception_steps, self.delivery_steps)
        data = {
            'cons_type_id': {
                'default_location_dest_id': input_loc.id,
                'default_location_src_id': output_loc.id,
             },
        }
        for field_name in data:
            data[field_name].update(create_data[field_name])

        for picking_type, values in data.items():
            sequence = IrSequenceSudo.create(sequence_data[picking_type])
            values.update(warehouse_id=self.id, color=color, sequence_id=sequence.id)
            warehouse_data[picking_type] = PickingType.create(values).id
        PickingType.browse(warehouse_data['cons_type_id']).write({
            'return_picking_type_id':
                warehouse_data.get('in_type_id', False),
        })
        return warehouse_data

    def _get_sequence_values(self):
        data = super(StockWarehouse, self)._get_sequence_values()
        return {
            **data,
            'cons_type_id': {
                'name': self.name + ' ' + _('Sequence consumption'),
                'prefix': self.code + '/CONS/', 'padding': 5,
                'company_id': self.company_id.id,
            },
        }

    def create(self, vals):
        warehouse = super(StockWarehouse, self).create(vals)
        new_vals = {}
        sub_locations = {
            'wh_cons_loc_id': {
                'name': _('Consumptions'),
                'usage': 'inventory',
            },
        }
        for field_name, values in sub_locations.items():
            values['location_id'] = vals['view_location_id']
            if vals.get('company_id'):
                values['company_id'] = vals.get('company_id')
            new_vals[field_name] = self.env['stock.location'].with_context(active_test=False).create(values).id
        warehouse.write(new_vals)
        return warehouse
