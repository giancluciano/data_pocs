"""Mock backend service: keeps writing customers and orders into Postgres.

Every tick it adds an order for a random customer, every few ticks a new customer,
and moves older orders along pending -> paid -> shipped (bumping updated_at).

Connection settings come from the standard libpq env vars (PGHOST, PGDATABASE,
PGUSER, PGPASSWORD). On any database error the process exits and Docker restarts it.
"""

import logging
import random
import time
import uuid
from datetime import timedelta
from decimal import Decimal

import psycopg

TICK_SECONDS = 2
NEW_CUSTOMER_EVERY_TICKS = 5  # ~1 new customer every 10s
PAID_AFTER = timedelta(seconds=30)  # pending -> paid
SHIPPED_AFTER = timedelta(minutes=2)  # paid -> shipped

FIRST_NAMES = ["Ana", "Bruno", "Carla", "Diego", "Elena", "Felipe", "Gabi", "Hugo", "Isabel", "João"]
LAST_NAMES = ["Silva", "Souza", "Costa", "Pereira", "Almeida", "Smith", "Müller", "García", "Rossi"]
COUNTRIES = ["BR", "AR", "PT", "US", "DE", "ES", "IT"]

SCHEMA = """
CREATE TABLE IF NOT EXISTS customers (
    id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name        text        NOT NULL,
    email       text        NOT NULL UNIQUE,
    country     char(2)     NOT NULL,
    created_at  timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS orders (
    id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    customer_id bigint        NOT NULL REFERENCES customers (id),
    amount      numeric(10,2) NOT NULL CHECK (amount > 0),
    status      text          NOT NULL DEFAULT 'pending'
                              CHECK (status IN ('pending', 'paid', 'shipped')),
    created_at  timestamptz   NOT NULL DEFAULT now(),
    updated_at  timestamptz   NOT NULL DEFAULT now()
);

-- Keeps the status update cheap: only open orders are indexed, shipped ones drop out.
CREATE INDEX IF NOT EXISTS orders_open_idx ON orders (status) WHERE status <> 'shipped';
"""


def new_customer(cur: psycopg.Cursor) -> None:
    first, last = random.choice(FIRST_NAMES), random.choice(LAST_NAMES)
    email = f"{first}.{last}.{uuid.uuid4().hex[:8]}@example.com".lower()
    cur.execute(
        "INSERT INTO customers (name, email, country) VALUES (%s, %s, %s)",
        (f"{first} {last}", email, random.choice(COUNTRIES)),
    )


def new_order(cur: psycopg.Cursor) -> None:
    amount = Decimal(random.randint(500, 50_000)) / 100  # 5.00 .. 500.00
    # shortcut: ORDER BY random() sorts all customers; fine up to ~100k rows, pick a random id if it gets slow.
    cur.execute(
        "INSERT INTO orders (customer_id, amount) SELECT id, %s FROM customers ORDER BY random() LIMIT 1",
        (amount,),
    )


def advance_orders(cur: psycopg.Cursor) -> int:
    cur.execute(
        """
        UPDATE orders
        SET status = CASE status WHEN 'pending' THEN 'paid' ELSE 'shipped' END,
            updated_at = now()
        WHERE (status = 'pending' AND created_at < now() - %s)
           OR (status = 'paid'    AND updated_at < now() - %s)
        """,
        (PAID_AFTER, SHIPPED_AFTER),
    )
    return cur.rowcount


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    with psycopg.connect(autocommit=True) as conn:
        conn.execute(SCHEMA)
        logging.info("connected, tables ready; writing every %ss", TICK_SECONDS)
        tick = 0
        while True:
            with conn.transaction(), conn.cursor() as cur:
                if tick % NEW_CUSTOMER_EVERY_TICKS == 0:
                    new_customer(cur)
                new_order(cur)
                advanced = advance_orders(cur)
            logging.info("tick %d: +1 order, %d orders advanced", tick, advanced)
            tick += 1
            time.sleep(TICK_SECONDS)


if __name__ == "__main__":
    main()
