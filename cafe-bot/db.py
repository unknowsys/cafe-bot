from contextlib import asynccontextmanager
from pathlib import Path

import aiosqlite

BASE_DIR = Path(__file__).resolve().parent


class Database:
    def __init__(self, path=BASE_DIR / "cafe.sqlite3"):
        self.path = path

    @asynccontextmanager
    async def connect(self):
        async with aiosqlite.connect(self.path) as connection:
            await connection.execute("PRAGMA foreign_keys = ON")
            connection.row_factory = aiosqlite.Row
            yield connection

    async def initialize(self):
        schema = (BASE_DIR / "schema.sql").read_text(encoding="utf-8")
        async with self.connect() as connection:
            await connection.executescript(schema)

    async def menu(self):
        async with self.connect() as connection:
            return await connection.execute_fetchall("SELECT * FROM dishes ORDER BY id")

    async def place_order(self, checkout_id, customer_id, name, items):
        total = sum(item["price"] * item["quantity"] for item in items)
        async with self.connect() as connection:
            # Клиент, заказ и позиции сохраняются одной транзакцией.
            await connection.execute("BEGIN IMMEDIATE")
            async with connection.execute(
                "SELECT id FROM orders WHERE checkout_id = ?", (checkout_id,)
            ) as cursor:
                existing = await cursor.fetchone()
            if existing:
                return existing["id"]

            await connection.execute(
                """INSERT INTO customers (telegram_id, name) VALUES (?, ?)
                   ON CONFLICT (telegram_id) DO UPDATE SET name = excluded.name""",
                (customer_id, name),
            )
            async with connection.execute(
                """INSERT INTO orders (checkout_id, customer_id, pickup_name, total)
                   VALUES (?, ?, ?, ?)""",
                (checkout_id, customer_id, name, total),
            ) as cursor:
                order_id = cursor.lastrowid

            # Название и цена фиксируются на момент оформления заказа.
            await connection.executemany(
                """INSERT INTO order_items (order_id, dish_id, dish_name, unit_price, quantity)
                   VALUES (?, ?, ?, ?, ?)""",
                [
                    (order_id, item["id"], item["name"], item["price"], item["quantity"])
                    for item in items
                ],
            )
            await connection.commit()
            return order_id

    async def customer_orders(self, customer_id):
        async with self.connect() as connection:
            return await connection.execute_fetchall(
                """SELECT id, total, status FROM orders
                   WHERE customer_id = ? ORDER BY id DESC LIMIT 10""",
                (customer_id,),
            )

    async def active_orders(self):
        async with self.connect() as connection:
            return await connection.execute_fetchall(
                """SELECT id, pickup_name, total, status,
                          (SELECT GROUP_CONCAT(dish_name || ' × ' || quantity, ', ')
                           FROM order_items WHERE order_id = orders.id) AS items
                   FROM orders WHERE status IN ('new', 'ready')
                   ORDER BY id LIMIT 10"""
            )

    async def change_status(self, order_id, current, new):
        async with self.connect() as connection:
            async with connection.execute(
                "UPDATE orders SET status = ? WHERE id = ? AND status = ?",
                (new, order_id, current),
            ) as cursor:
                changed = cursor.rowcount == 1
            await connection.commit()
            return changed
