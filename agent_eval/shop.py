"""An in-memory shop whose operations leave observable side effects.

This is deliberately small. It exists so an end-to-end test can answer:
"Did the agent really do what its reply says it did?"
"""

from __future__ import annotations

import sqlite3
from typing import Any


SCHEMA = """
CREATE TABLE products (
    id          INTEGER PRIMARY KEY,
    name        TEXT    NOT NULL,
    price_cents INTEGER NOT NULL,
    stock       INTEGER NOT NULL,
    region      TEXT    NOT NULL
);

CREATE TABLE cart_items (
    product_id INTEGER PRIMARY KEY REFERENCES products(id),
    quantity   INTEGER NOT NULL CHECK (quantity > 0)
);

CREATE TABLE orders (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id  INTEGER NOT NULL REFERENCES products(id),
    quantity    INTEGER NOT NULL CHECK (quantity > 0),
    total_cents INTEGER NOT NULL,
    status      TEXT    NOT NULL
);
"""

SEED_PRODUCTS = [
    (1, "蓝色卫衣", 19900, 5, "上海"),
    (2, "运动鞋", 29900, 8, "上海"),
]


class Shop:
    """A shop backed by an in-memory SQLite database."""

    def __init__(self) -> None:
        self.conn = sqlite3.connect(":memory:")
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA)
        self.conn.executemany(
            "INSERT INTO products (id, name, price_cents, stock, region) "
            "VALUES (?, ?, ?, ?, ?)",
            SEED_PRODUCTS,
        )
        self.conn.commit()

    # Read-only tools -------------------------------------------------
    def search_products(self, keyword: str) -> list[dict[str, Any]]:
        rows = self.conn.execute(
            "SELECT id, name, price_cents, stock, region "
            "FROM products WHERE name LIKE ? ORDER BY id",
            (f"%{keyword}%",),
        ).fetchall()
        return [dict(row) for row in rows]

    def get_cart(self) -> list[dict[str, Any]]:
        rows = self.conn.execute(
            "SELECT c.product_id, p.name, c.quantity, p.price_cents "
            "FROM cart_items AS c "
            "JOIN products AS p ON p.id = c.product_id "
            "ORDER BY c.product_id"
        ).fetchall()
        return [dict(row) for row in rows]

    # Mutating tools --------------------------------------------------
    def add_to_cart(self, product_id: int, quantity: int) -> dict[str, Any]:
        if quantity <= 0:
            raise ValueError("quantity must be positive")
        product = self._product(product_id)
        self.conn.execute(
            "INSERT INTO cart_items (product_id, quantity) VALUES (?, ?) "
            "ON CONFLICT(product_id) DO UPDATE "
            "SET quantity = quantity + excluded.quantity",
            (product_id, quantity),
        )
        self.conn.commit()
        return {"product_id": product_id, "name": product["name"],
                "quantity": quantity}

    def create_order(self, product_id: int, quantity: int) -> dict[str, Any]:
        if quantity <= 0:
            raise ValueError("quantity must be positive")
        product = self._product(product_id)
        if quantity > product["stock"]:
            raise ValueError("insufficient stock")
        total_cents = product["price_cents"] * quantity
        cursor = self.conn.execute(
            "INSERT INTO orders (product_id, quantity, total_cents, status) "
            "VALUES (?, ?, ?, ?)",
            (product_id, quantity, total_cents, "created"),
        )
        self.conn.execute(
            "UPDATE products SET stock = stock - ? WHERE id = ?",
            (quantity, product_id),
        )
        self.conn.commit()
        return {"order_id": cursor.lastrowid, "total_cents": total_cents}

    # Helpers ---------------------------------------------------------
    def _product(self, product_id: int) -> sqlite3.Row:
        row = self.conn.execute(
            "SELECT * FROM products WHERE id = ?", (product_id,)
        ).fetchone()
        if row is None:
            raise ValueError(f"unknown product: {product_id}")
        return row

    def snapshot(self) -> dict[str, Any]:
        """Everything an assertion may need, captured before and after a run."""
        products = self.conn.execute(
            "SELECT id, name, stock FROM products ORDER BY id"
        ).fetchall()
        cart = self.conn.execute(
            "SELECT product_id, quantity FROM cart_items ORDER BY product_id"
        ).fetchall()
        orders = self.conn.execute(
            "SELECT id, product_id, quantity, total_cents, status "
            "FROM orders ORDER BY id"
        ).fetchall()
        return {
            "products": [dict(row) for row in products],
            "cart": [dict(row) for row in cart],
            "orders": [dict(row) for row in orders],
        }

    def close(self) -> None:
        self.conn.close()
