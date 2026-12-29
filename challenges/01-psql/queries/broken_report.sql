-- Intentionally buggy starter report for Challenge 1 (psql basics).
-- Ask FreeHand to inspect the data, spot why these numbers are off, and fix it!
--
-- Known issues to discover:
--   1. Mixed-case order status ('Completed' vs 'completed') is missed by exact match
--   2. Negative-quantity rows in order_items distort revenue
--   3. Duplicate customer email ('maya.lin@example.com') splits one customer across two IDs

SELECT
    c.region,
    COUNT(o.order_id) AS order_count,
    SUM(oi.quantity * oi.unit_price) AS total_revenue
FROM orders o
JOIN customers c ON c.customer_id = o.customer_id
JOIN order_items oi ON oi.order_id = o.order_id
WHERE o.status = 'completed'
GROUP BY c.region
ORDER BY total_revenue DESC;
