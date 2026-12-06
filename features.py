"""Step 7: feature engineering. Produces order-, customer- and seller-level tables."""
import pandas as pd


def build_features(d: dict) -> dict:
    o, oi, pay, rev = d["orders"].copy(), d["order_items"], d["payments"], d["reviews"]
    items = oi.groupby("order_id").agg(items_value=("price", "sum"), freight_total=("freight_value", "sum"),
                                       item_count=("order_item_id", "count")).reset_index()
    pay_o = pay.groupby("order_id").agg(payment_value=("payment_value", "sum"),
                                        payment_type=("payment_type", lambda s: s.mode().iat[0]),
                                        installments=("payment_installments", "max")).reset_index()
    o = (o.merge(items, on="order_id", how="left").merge(pay_o, on="order_id", how="left")
          .merge(rev[["order_id", "review_score"]], on="order_id", how="left")
          .merge(d["customers"][["customer_id", "customer_unique_id", "customer_state", "customer_city"]],
                 on="customer_id", how="left"))
    o["total_order_value"] = o["items_value"] + o["freight_total"]
    o["delivery_days"] = (o.order_delivered_customer_date - o.order_purchase_timestamp).dt.total_seconds() / 86400
    o["delivery_delay_days"] = (o.order_delivered_customer_date - o.order_estimated_delivery_date).dt.total_seconds() / 86400
    delivered = o.order_delivered_customer_date.notna()
    o["is_late"] = (o.delivery_delay_days > 0).astype("float").where(delivered)
    o["delivery_status"] = o["is_late"].map({0.0: "On Time", 1.0: "Delayed"})
    o["purchase_month"] = o.order_purchase_timestamp.dt.to_period("M").astype(str)

    # customer_unique_id = the real person (customer_id changes per order)
    valid = o[o.order_status != "canceled"]
    cust = valid.groupby("customer_unique_id").agg(
        customer_order_count=("order_id", "nunique"), customer_total_spending=("total_order_value", "sum"),
        avg_order_value=("total_order_value", "mean"), first_order=("order_purchase_timestamp", "min"),
        last_order=("order_purchase_timestamp", "max")).reset_index()
    cust["is_repeat_customer"] = (cust.customer_order_count > 1).astype(int)
    o["is_repeat_customer"] = o.customer_unique_id.map(cust.set_index("customer_unique_id").is_repeat_customer)

    s = oi.merge(o[["order_id", "review_score", "order_status"]], on="order_id")
    s = s[s.order_status != "canceled"]
    sell = s.groupby("seller_id").agg(seller_revenue=("price", "sum"), seller_order_count=("order_id", "nunique"),
                                      seller_avg_review=("review_score", "mean")).reset_index()
    order_cols = ["order_id", "customer_id", "customer_unique_id", "customer_state", "customer_city", "order_status",
                  "order_purchase_timestamp", "purchase_month", "items_value", "freight_total", "total_order_value",
                  "item_count", "payment_value", "payment_type", "installments", "delivery_days",
                  "delivery_delay_days", "is_late", "delivery_status", "review_score", "is_repeat_customer"]
    return {"order_features": o[order_cols], "customer_features": cust, "seller_features": sell}
