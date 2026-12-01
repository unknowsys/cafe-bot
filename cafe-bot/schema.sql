CREATE TABLE IF NOT EXISTS dishes (
    id INTEGER PRIMARY KEY,
    category TEXT NOT NULL,
    name TEXT NOT NULL UNIQUE,
    price INTEGER NOT NULL CHECK (price > 0)
);

CREATE TABLE IF NOT EXISTS customers (
    telegram_id INTEGER PRIMARY KEY,
    name TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY,
    checkout_id TEXT NOT NULL UNIQUE,
    customer_id INTEGER NOT NULL REFERENCES customers(telegram_id),
    pickup_name TEXT NOT NULL,
    total INTEGER NOT NULL CHECK (total > 0),
    status TEXT NOT NULL DEFAULT 'new' CHECK (status IN ('new', 'ready', 'issued')),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS order_items (
    order_id INTEGER NOT NULL REFERENCES orders(id),
    dish_id INTEGER NOT NULL REFERENCES dishes(id),
    dish_name TEXT NOT NULL,
    unit_price INTEGER NOT NULL CHECK (unit_price > 0),
    quantity INTEGER NOT NULL CHECK (quantity BETWEEN 1 AND 9),
    PRIMARY KEY (order_id, dish_id)
);

INSERT OR IGNORE INTO dishes (id, category, name, price) VALUES
    (1, 'Пицца', 'Маргарита', 490),
    (2, 'Пицца', 'Пепперони', 570),
    (3, 'Горячее', 'Паста с курицей', 380),
    (4, 'Горячее', 'Куриный суп', 240),
    (5, 'Салаты', 'Греческий салат', 290),
    (6, 'Десерты', 'Чизкейк', 230),
    (7, 'Напитки', 'Ягодный морс', 120);
