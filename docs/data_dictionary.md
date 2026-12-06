# Data dictionary and ER relationships

| Table | Primary key | Foreign keys | Description |
|---|---|---|---|
| customers | customer_id | | One row per order-customer link; `customer_unique_id` identifies the real person |
| orders | order_id | customer_id → customers | Status and lifecycle timestamps (purchase, approval, carrier, delivery, estimate) |
| order_items | (order_id, order_item_id) | order_id → orders, product_id → products, seller_id → sellers | One row per item in an order: price, freight, shipping limit |
| payments | (order_id, payment_sequential) | order_id → orders | Payment type, instalments, value (an order can have several payments) |
| reviews | review_id | order_id → orders | 1-5 score and optional comment (cleaned to one review per order) |
| products | product_id | | Category (Portuguese + English), dimensions, weight, photos |
| sellers | seller_id | | Seller location |
| geolocation | zip_code_prefix | | Lat/long centroid per zip prefix (1M raw rows collapsed) |
| order_features | order_id | order_id → orders | Engineered: total_order_value, delivery_days, delivery_delay_days, is_late, delivery_status, review_score, is_repeat_customer |
| customer_features | customer_unique_id | | customer_order_count, customer_total_spending, avg_order_value, is_repeat_customer |
| seller_features | seller_id | seller_id → sellers | seller_revenue, seller_order_count, seller_avg_review |

```
customers 1──* orders 1──* order_items *──1 products
                  │  └──────────────────* ──1 sellers
                  ├──* payments
                  └──1 reviews (after cleaning)
```
