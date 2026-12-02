# Copyright 2019 ForgeFlow S.L. (https://www.forgeflow.com)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

from odoo import Command
from odoo.tests.common import TransactionCase


class TestAccountMoveLineStockInfo(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env = cls.env(context=dict(cls.env.context, tracking_disable=True))
        cls.product_model = cls.env["product.product"]
        cls.product_ctg_model = cls.env["product.category"]
        cls.account_model = cls.env["account.account"]
        cls.stock_picking_model = cls.env["stock.picking"]
        cls.res_users_model = cls.env["res.users"]

        cls.location_stock = cls.env.ref("stock.stock_location_stock")
        cls.location_supplier = cls.env.ref("stock.stock_location_suppliers")
        cls.location_customer = cls.env.ref("stock.stock_location_customers")
        cls.company = cls.env.ref("base.main_company")
        cls.picking_type_in = cls.env.ref("stock.picking_type_in")
        cls.picking_type_out = cls.env.ref("stock.picking_type_out")
        cls.group_stock_manager = cls.env.ref("stock.group_stock_manager")
        cls.group_account_invoice = cls.env.ref("account.group_account_invoice")
        cls.group_account_manager = cls.env.ref("account.group_account_manager")

        cls.account_grni = cls._create_account(
            "liability_current", "Goods Received Not Invoiced", "AMLSI1"
        )
        cls.account_cogs = cls._create_account(
            "expense", "Cost of Goods Sold", "AMLSI2"
        )
        cls.account_inventory = cls._create_account(
            "asset_current", "Inventory", "AMLSI3"
        )
        # В 19 запис от склада има само при сметка на локацията
        cls.location_supplier.valuation_account_id = cls.account_grni
        cls.location_customer.valuation_account_id = cls.account_cogs
        if not cls.company.account_stock_journal_id:
            cls.company.account_stock_journal_id = cls.env["account.journal"].create(
                {
                    "name": "Inventory Valuation",
                    "code": "AMLSI",
                    "type": "general",
                    "company_id": cls.company.id,
                }
            )

        product_ctg = cls.product_ctg_model.create(
            {
                "name": "test_product_ctg",
                "property_valuation": "real_time",
                "property_cost_method": "standard",
                "property_stock_valuation_account_id": cls.account_inventory.id,
            }
        )
        cls.product = cls._create_product("test_product", product_ctg)
        cls.product_2 = cls._create_product("test_product_2", product_ctg)

        cls.stock_manager = cls._create_user(
            "stock_manager", cls.group_stock_manager | cls.group_account_invoice
        )
        cls.account_invoice = cls._create_user(
            "account_invoice", cls.group_account_invoice
        )
        cls.account_manager = cls._create_user(
            "account_manager", cls.group_account_manager
        )

    @classmethod
    def _create_user(cls, login, groups):
        return cls.res_users_model.with_context(no_reset_password=True).create(
            {
                "name": "Test User",
                "login": login,
                "password": "demo",
                "email": "test@yourcompany.com",
                "company_id": cls.company.id,
                "company_ids": [Command.set(cls.company.ids)],
                "group_ids": [Command.set(groups.ids)],
            }
        )

    @classmethod
    def _create_account(cls, acc_type, name, code):
        return cls.account_model.create(
            {
                "name": name,
                "code": code,
                "account_type": acc_type,
                "company_ids": [Command.set(cls.company.ids)],
            }
        )

    @classmethod
    def _create_product(cls, name, categ):
        return cls.product_model.create(
            {
                "name": name,
                "categ_id": categ.id,
                "type": "consu",
                "is_storable": True,
                "standard_price": 1.0,
                "list_price": 1.0,
            }
        )

    def _create_picking(self, picking_type, location, location_dest, products):
        return self.stock_picking_model.with_user(self.stock_manager).create(
            {
                "picking_type_id": picking_type.id,
                "location_id": location.id,
                "location_dest_id": location_dest.id,
                "move_ids": [
                    Command.create(
                        {
                            "product_id": product.id,
                            "product_uom": product.uom_id.id,
                            "product_uom_qty": 3,
                            "location_id": location.id,
                            "location_dest_id": location_dest.id,
                            "price_unit": 10,
                        }
                    )
                    for product in products
                ],
            }
        )

    def _validate(self, picking):
        picking.action_confirm()
        for move in picking.move_ids:
            move.quantity = 1
            move.picked = True
        picking._action_done()

    def test_account_move_line_stock_move(self):
        """Processing incoming and outgoing pickings, the journal items
        generated by the stock moves contain their stock move.
        """
        picking_in = self._create_picking(
            self.picking_type_in,
            self.location_supplier,
            self.location_stock,
            self.product | self.product_2,
        )
        self._validate(picking_in)

        # Ядрото слага двете движения в един запис
        self.assertEqual(len(picking_in.move_ids.account_move_id), 1)
        account_move_line = self.env["account.move.line"]
        for move in picking_in.move_ids:
            self.assertEqual(len(move.account_move_line_ids), 2)
            self.assertEqual(move.account_move_line_ids.move_id, move.account_move_id)
            self.assertEqual(move.account_move_line_ids.product_id, move.product_id)
            account_move_line = move.account_move_line_ids[:1]

        picking_out = self._create_picking(
            self.picking_type_out,
            self.location_stock,
            self.location_customer,
            self.product,
        )
        self._validate(picking_out)

        for move in picking_out.move_ids:
            self.assertEqual(len(move.account_move_line_ids), 2)

        # Test that the account invoice user can access to the stock info
        self.assertTrue(account_move_line.with_user(self.account_invoice).stock_move_id)

        # Test that the account manager can access to the stock info
        self.assertTrue(account_move_line.with_user(self.account_manager).stock_move_id)
