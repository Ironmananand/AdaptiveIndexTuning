
-- Changed workload: product searches and sales

-- Q1: Products within a category
SELECT * FROM products
WHERE category_id = 1;

-- Q2: Products within another category
SELECT * FROM products
WHERE category_id = 18;

-- Q3: Products within a price range
SELECT * FROM products
WHERE price BETWEEN 100 AND 150;

-- Q4: Category products sorted by price
SELECT * FROM products
WHERE category_id = 1
ORDER BY price;

-- Q5: Active products of a brand
SELECT * FROM products
WHERE brand_id = 11
AND is_active = TRUE;

-- Q6: Sales records of a product
SELECT * FROM order_items
WHERE product_id = 1;

-- Q7: Sales records of another product
SELECT * FROM order_items
WHERE product_id = 2;

-- Q8: Total units sold for a product
SELECT SUM(quantity)
FROM order_items
WHERE product_id = 3;

-- Q9: Orders containing a particular product
SELECT o.id, o.created_at, oi.quantity
FROM order_items oi
JOIN orders o ON oi.order_id = o.id
WHERE oi.product_id = 1;

-- Q10: Affordable products in a category
SELECT * FROM products
WHERE category_id = 18
AND price < 100
ORDER BY price
LIMIT 20;
