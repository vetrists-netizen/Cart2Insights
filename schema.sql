-- Cart2Insights schema (portable across MySQL 8 and SQLite). Parents are created before children.
DROP TABLE IF EXISTS seller_features;
DROP TABLE IF EXISTS customer_features;
DROP TABLE IF EXISTS order_features;
DROP TABLE IF EXISTS reviews;
DROP TABLE IF EXISTS payments;
DROP TABLE IF EXISTS order_items;
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS products;
DROP TABLE IF EXISTS sellers;
DROP TABLE IF EXISTS customers;
DROP TABLE IF EXISTS geolocation;

CREATE TABLE geolocation (
    geolocation_zip_code_prefix VARCHAR(5) PRIMARY KEY,
    geolocation_lat DOUBLE, geolocation_lng DOUBLE,
    geolocation_city VARCHAR(100), geolocation_state CHAR(2)
);
CREATE TABLE customers (
    customer_id VARCHAR(32) PRIMARY KEY,
    customer_unique_id VARCHAR(32) NOT NULL,
    customer_zip_code_prefix VARCHAR(5), customer_city VARCHAR(100), customer_state CHAR(2)
);
CREATE TABLE sellers (
    seller_id VARCHAR(32) PRIMARY KEY,
    seller_zip_code_prefix VARCHAR(5), seller_city VARCHAR(100), seller_state CHAR(2)
);
CREATE TABLE products (
    product_id VARCHAR(32) PRIMARY KEY,
    product_category_name VARCHAR(100), product_category_name_english VARCHAR(100),
    product_name_length DOUBLE, product_description_length DOUBLE, product_photos_qty DOUBLE,
    product_weight_g DOUBLE, product_length_cm DOUBLE, product_height_cm DOUBLE, product_width_cm DOUBLE
);
CREATE TABLE orders (
    order_id VARCHAR(32) PRIMARY KEY,
    customer_id VARCHAR(32) NOT NULL,
    order_status VARCHAR(20),
    order_purchase_timestamp DATETIME, order_approved_at DATETIME,
    order_delivered_carrier_date DATETIME, order_delivered_customer_date DATETIME,
    order_estimated_delivery_date DATETIME,
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
);
CREATE TABLE order_items (
    order_id VARCHAR(32) NOT NULL, order_item_id INT NOT NULL,
    product_id VARCHAR(32) NOT NULL, seller_id VARCHAR(32) NOT NULL,
    shipping_limit_date DATETIME, price DOUBLE, freight_value DOUBLE,
    PRIMARY KEY (order_id, order_item_id),
    FOREIGN KEY (order_id) REFERENCES orders(order_id),
    FOREIGN KEY (product_id) REFERENCES products(product_id),
    FOREIGN KEY (seller_id) REFERENCES sellers(seller_id)
);
CREATE TABLE payments (
    order_id VARCHAR(32) NOT NULL, payment_sequential INT NOT NULL,
    payment_type VARCHAR(20), payment_installments INT, payment_value DOUBLE,
    PRIMARY KEY (order_id, payment_sequential),
    FOREIGN KEY (order_id) REFERENCES orders(order_id)
);
CREATE TABLE reviews (
    review_id VARCHAR(32) PRIMARY KEY,
    order_id VARCHAR(32) NOT NULL, review_score INT,
    review_comment_title TEXT, review_comment_message TEXT,
    review_creation_date DATETIME, review_answer_timestamp DATETIME,
    FOREIGN KEY (order_id) REFERENCES orders(order_id)
);

-- Engineered feature tables (built in Python, Step 7)
CREATE TABLE order_features (
    order_id VARCHAR(32) PRIMARY KEY, customer_id VARCHAR(32), customer_unique_id VARCHAR(32),
    customer_state CHAR(2), customer_city VARCHAR(100), order_status VARCHAR(20),
    order_purchase_timestamp DATETIME, purchase_month CHAR(7),
    items_value DOUBLE, freight_total DOUBLE, total_order_value DOUBLE, item_count INT,
    payment_value DOUBLE, payment_type VARCHAR(20), installments INT,
    delivery_days DOUBLE, delivery_delay_days DOUBLE, is_late DOUBLE, delivery_status VARCHAR(10),
    review_score DOUBLE, is_repeat_customer INT,
    FOREIGN KEY (order_id) REFERENCES orders(order_id)
);
CREATE TABLE customer_features (
    customer_unique_id VARCHAR(32) PRIMARY KEY,
    customer_order_count INT, customer_total_spending DOUBLE, avg_order_value DOUBLE,
    first_order DATETIME, last_order DATETIME, is_repeat_customer INT
);
CREATE TABLE seller_features (
    seller_id VARCHAR(32) PRIMARY KEY,
    seller_revenue DOUBLE, seller_order_count INT, seller_avg_review DOUBLE,
    FOREIGN KEY (seller_id) REFERENCES sellers(seller_id)
);
CREATE INDEX idx_orders_customer ON orders(customer_id);
CREATE INDEX idx_items_product ON order_items(product_id);
CREATE INDEX idx_items_seller ON order_items(seller_id);
CREATE INDEX idx_ofeat_month ON order_features(purchase_month);
CREATE INDEX idx_ofeat_state ON order_features(customer_state);
