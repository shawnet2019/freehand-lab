-- Starter Power BI schema & incomplete view for Challenge 2.
-- Ask FreeHand to turn this into a clean star schema under the `pbi` schema:
--   - pbi.dim_date      (date_key, date, year, quarter, month_num, month_name, year_month)
--   - pbi.dim_customer  (deduplicated by email, with clean region & city)
--   - pbi.dim_product   (product_id, sku, product_name, category, unit_price, unit_cost)
--   - pbi.fact_sales    (clean completed orders only, positive quantities, revenue, cost, profit)

CREATE SCHEMA IF NOT EXISTS pbi;

-- Starter (incomplete!) view — missing status normalization, negative qty filter, and profit columns.
CREATE OR REPLACE VIEW pbi.fact_sales_raw AS
SELECT
    oi.order_item_id,
    o.order_id,
    o.order_date,
    o.customer_id,
    oi.product_id,
    o.channel,
    oi.quantity,
    oi.unit_price,
    (oi.quantity * oi.unit_price) AS line_revenue
FROM orders o
JOIN order_items oi ON oi.order_id = o.order_id;
