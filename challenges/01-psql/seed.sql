-- FreeHand Lab: Deterministic Retail Seed Data (2025-2026)
-- Includes a few deliberate beginner-friendly data quality issues:
--   1. Duplicate customer email ('maya.lin@example.com' has two customer_ids)
--   2. Mixed-case order status ('Completed' vs 'completed') plus 'cancelled'
--   3. Two negative-quantity return rows inside order_items

INSERT INTO customers (full_name, email, city, region, signup_date) VALUES
('Maya Lin',         'maya.lin@example.com',      'Toronto',     'East',    '2024-11-05'),
('Liam Patel',       'liam.patel@example.com',    'Vancouver',   'West',    '2024-11-18'),
('Chloe Martin',     'chloe.martin@example.com',  'Montreal',    'East',    '2024-12-02'),
('Noah Tremblay',    'noah.t@example.com',        'Calgary',     'West',    '2024-12-14'),
('Ava Singh',        'ava.singh@example.com',     'Ottawa',      'East',    '2025-01-08'),
('Ethan Chen',       'ethan.chen@example.com',    'Seattle',     'West',    '2025-01-21'),
('Sofia Rossi',      'sofia.rossi@example.com',   'Chicago',     'Central', '2025-02-03'),
('Lucas Kim',        'lucas.kim@example.com',     'Austin',      'Central', '2025-02-19'),
('Emma Wilson',      'emma.wilson@example.com',   'Boston',      'East',    '2025-03-04'),
('Oliver Brown',     'oliver.brown@example.com',  'Denver',      'West',    '2025-03-17'),
('Amelia Davis',     'amelia.davis@example.com',  'Winnipeg',    'Central', '2025-04-02'),
('James Garcia',     'james.garcia@example.com',  'Dallas',      'Central', '2025-04-25'),
('Harper Miller',    'harper.miller@example.com', 'Halifax',     'East',    '2025-05-10'),
('Benjamin Lee',     'ben.lee@example.com',       'Portland',    'West',    '2025-06-01'),
('Mia Anderson',     'mia.anderson@example.com',  'Minneapolis', 'Central', '2025-06-18'),
('Maya Lin (Dup)',   'maya.lin@example.com',      'Toronto',     'East',    '2025-07-01');

INSERT INTO products (sku, product_name, category, unit_price, unit_cost) VALUES
('EL-101', '27-inch 4K Monitor',         'Electronics',  399.00, 240.00),
('EL-102', 'USB-C Docking Station',      'Electronics',  149.00,  82.00),
('EL-103', 'Mechanical Keyboard',        'Electronics',  129.00,  65.00),
('EL-104', 'Ergonomic Wireless Mouse',   'Electronics',   79.00,  34.00),
('HO-201', 'Standing Desk Converter',    'Home Office',  259.00, 145.00),
('HO-202', 'Mesh Ergonomic Chair',       'Home Office',  349.00, 195.00),
('HO-203', 'LED Desk Lamp',              'Home Office',   54.00,  22.00),
('AC-301', 'Aluminum Laptop Stand',      'Accessories',   45.00,  16.00),
('AC-302', 'Braided USB-C Cable (2m)',   'Accessories',   19.00,   5.50),
('AC-303', 'Desk Mat XL',                'Accessories',   32.00,  11.00),
('AU-401', 'Noise-Cancelling Headset',   'Audio',        229.00, 120.00),
('AU-402', 'USB Condenser Microphone',   'Audio',        119.00,  58.00);

-- Generate 240 deterministic orders spanning Jan 2025 through Dec 2026 (2 full years for Power BI YoY/YTD)
INSERT INTO orders (customer_id, order_date, status, channel)
SELECT
    ((g - 1) % 16) + 1 AS customer_id,
    DATE '2025-01-03' + ((g * 3) % 720) AS order_date,
    CASE
        WHEN g % 19 = 0 THEN 'cancelled'
        WHEN g % 11 = 0 THEN 'Completed'   -- Deliberate mixed-case status!
        ELSE 'completed'
    END AS status,
    CASE (g % 3)
        WHEN 0 THEN 'Online'
        WHEN 1 THEN 'Partner'
        ELSE 'Direct'
    END AS channel
FROM generate_series(1, 240) AS g;

-- Generate 2 line items per order (480 rows)
INSERT INTO order_items (order_id, product_id, quantity, unit_price)
SELECT
    o.order_id,
    ((o.order_id + item_idx * 3) % 12) + 1 AS product_id,
    ((o.order_id + item_idx) % 4) + 1 AS quantity,
    p.unit_price
FROM orders o
CROSS JOIN generate_series(1, 2) AS item_idx
JOIN products p
  ON p.product_id = ((o.order_id + item_idx * 3) % 12) + 1;

-- Deliberate data issue #3: two negative-quantity rows (unflagged returns)
UPDATE order_items
SET quantity = -2
WHERE order_item_id IN (42, 187);
