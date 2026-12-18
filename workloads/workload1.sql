
-- Initial workload: normal order operations

-- Q1: Orders of a particular user
SELECT * FROM orders
WHERE user_id = 1272;

-- Q2: Orders of another user
SELECT * FROM orders
WHERE user_id = 5691;

-- Q3: Customer order history
SELECT * FROM orders
WHERE user_id = 29
ORDER BY created_at DESC;

-- Q4: Recent orders
SELECT * FROM orders
WHERE created_at >= '2024-10-01'
AND created_at < '2024-10-08';

-- Q5: Pending orders within a date range
SELECT * FROM orders
WHERE order_status_id = 3
AND created_at >= '2024-07-01'
AND created_at < '2024-08-01';

-- Q6: Items belonging to a particular order
SELECT * FROM order_items
WHERE order_id = 1;

-- Q7: Items belonging to another order
SELECT * FROM order_items
WHERE order_id = 1000;

-- Q8: Customer orders with product details
SELECT o.id, o.created_at, p.name, oi.quantity
FROM orders o
JOIN order_items oi ON o.id = oi.order_id
JOIN products p ON oi.product_id = p.id
WHERE o.user_id = 1272;

-- Q9: Delivered orders of a customer
SELECT * FROM orders
WHERE user_id = 1272
AND order_status_id = 5;

-- Q10: Recent customer orders
SELECT * FROM orders
WHERE user_id = 5691
ORDER BY created_at DESC
LIMIT 10;
