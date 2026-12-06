-- Cart2Insights: business questions answered in SQL (portable MySQL 8 / SQLite 3.25+).
-- Revenue = item price (excludes freight). Cancelled/unavailable orders are excluded from sales metrics.

-- Q1 KPI overview
SELECT ROUND(SUM(oi.price),2) AS total_revenue,
       COUNT(DISTINCT o.order_id) AS total_orders,
       COUNT(DISTINCT c.customer_unique_id) AS total_customers,
       COUNT(DISTINCT oi.seller_id) AS total_sellers,
       ROUND(SUM(oi.price)/COUNT(DISTINCT o.order_id),2) AS avg_order_value
FROM orders o
JOIN order_items oi ON oi.order_id = o.order_id
JOIN customers c ON c.customer_id = o.customer_id
WHERE o.order_status NOT IN ('canceled','unavailable');

-- Q2 Monthly revenue with month-over-month growth (window function: LAG)
WITH monthly AS (
    SELECT ofe.purchase_month, ROUND(SUM(oi.price),2) AS revenue, COUNT(DISTINCT ofe.order_id) AS orders
    FROM order_features ofe JOIN order_items oi ON oi.order_id = ofe.order_id
    WHERE ofe.order_status NOT IN ('canceled','unavailable')
    GROUP BY ofe.purchase_month)
SELECT purchase_month, revenue, orders,
       ROUND(100.0*(revenue - LAG(revenue) OVER (ORDER BY purchase_month))
             / LAG(revenue) OVER (ORDER BY purchase_month),1) AS mom_growth_pct
FROM monthly ORDER BY purchase_month;

-- Q3 Top 10 categories by revenue with share of total (window function: SUM() OVER ())
SELECT p.product_category_name_english AS category,
       ROUND(SUM(oi.price),2) AS revenue, COUNT(*) AS items_sold,
       ROUND(100.0*SUM(oi.price)/SUM(SUM(oi.price)) OVER (),2) AS revenue_share_pct
FROM order_items oi JOIN products p ON p.product_id = oi.product_id
JOIN orders o ON o.order_id = oi.order_id
WHERE o.order_status NOT IN ('canceled','unavailable')
GROUP BY p.product_category_name_english ORDER BY revenue DESC LIMIT 10;

-- Q4 Top 3 products per category (window function: ROW_NUMBER partitioned)
WITH ranked AS (
    SELECT p.product_category_name_english AS category, oi.product_id, ROUND(SUM(oi.price),2) AS revenue,
           ROW_NUMBER() OVER (PARTITION BY p.product_category_name_english ORDER BY SUM(oi.price) DESC) AS rn
    FROM order_items oi JOIN products p ON p.product_id = oi.product_id
    GROUP BY p.product_category_name_english, oi.product_id)
SELECT category, product_id, revenue FROM ranked WHERE rn <= 3 ORDER BY category, rn;

-- Q5 Repeat vs one-time customers (subquery)
SELECT CASE WHEN customer_order_count > 1 THEN 'Repeat' ELSE 'One-time' END AS segment,
       COUNT(*) AS customers, ROUND(AVG(customer_total_spending),2) AS avg_spend,
       ROUND(100.0*COUNT(*)/(SELECT COUNT(*) FROM customer_features),2) AS pct_of_customers
FROM customer_features GROUP BY segment;

-- Q6 Sellers: revenue, review and rank (HAVING filters out tiny sellers)
SELECT s.seller_id, s.seller_state, f.seller_revenue, f.seller_order_count,
       ROUND(f.seller_avg_review,2) AS avg_review,
       RANK() OVER (ORDER BY f.seller_revenue DESC) AS revenue_rank
FROM seller_features f JOIN sellers s ON s.seller_id = f.seller_id
WHERE f.seller_order_count >= 30 ORDER BY revenue_rank LIMIT 15;

-- Q7 Delivery performance by customer state (GROUP BY ... HAVING)
SELECT customer_state, COUNT(*) AS delivered_orders,
       ROUND(AVG(delivery_days),1) AS avg_delivery_days,
       ROUND(100.0*AVG(is_late),1) AS pct_delayed
FROM order_features WHERE delivery_days IS NOT NULL
GROUP BY customer_state HAVING COUNT(*) >= 100 ORDER BY pct_delayed DESC;

-- Q8 Review score by delivery status
SELECT delivery_status, COUNT(*) AS orders, ROUND(AVG(review_score),2) AS avg_review,
       ROUND(100.0*SUM(CASE WHEN review_score <= 2 THEN 1 ELSE 0 END)/COUNT(*),1) AS pct_bad_reviews
FROM order_features WHERE delivery_status IS NOT NULL AND review_score IS NOT NULL
GROUP BY delivery_status;

-- Q9 Payment mix (CTE + share)
WITH p AS (SELECT payment_type, COUNT(DISTINCT order_id) AS orders, SUM(payment_value) AS value FROM payments GROUP BY payment_type)
SELECT payment_type, orders, ROUND(value,2) AS value, ROUND(100.0*value/(SELECT SUM(value) FROM p),2) AS pct_value
FROM p ORDER BY value DESC;

-- Q10 Top 10 customers by spend with running share (window function: cumulative SUM)
WITH top AS (SELECT customer_unique_id, customer_total_spending, customer_order_count FROM customer_features
             ORDER BY customer_total_spending DESC LIMIT 10)
SELECT customer_unique_id, customer_order_count, ROUND(customer_total_spending,2) AS spend,
       ROUND(SUM(customer_total_spending) OVER (ORDER BY customer_total_spending DESC),2) AS cumulative_spend
FROM top;
