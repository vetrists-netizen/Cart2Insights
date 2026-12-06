"""Step 8: exploratory data analysis. Pulls data from SQL and saves figures to reports/figures."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns
import pandas as pd
import db
from config import FIG_DIR

sns.set_theme(style="whitegrid", palette="deep")
FIG_DIR.mkdir(parents=True, exist_ok=True)
OK = "o.order_status NOT IN ('canceled','unavailable')"


def save(name):
    plt.tight_layout(); plt.savefig(FIG_DIR / f"{name}.png", dpi=140); plt.close()


def main():
    of = db.read_sql("SELECT * FROM order_features")
    sales = of[~of.order_status.isin(["canceled", "unavailable"])]

    # --- Univariate
    plt.figure(figsize=(7, 4)); sns.countplot(x="review_score", data=of.dropna(subset=["review_score"]).astype({"review_score": int}))
    plt.title("Review score distribution"); save("01_review_distribution")

    plt.figure(figsize=(7, 4)); sns.histplot(sales.total_order_value.clip(upper=sales.total_order_value.quantile(.99)), bins=50)
    plt.title("Order value distribution (clipped at 99th pct, right-skewed)"); plt.xlabel("Order value (BRL)"); save("02_order_value_dist")

    plt.figure(figsize=(7, 4)); sns.histplot(of.delivery_days.dropna().clip(upper=60), bins=50)
    plt.title("Delivery time (days, clipped at 60)"); save("03_delivery_days_dist")

    # --- Trend
    m = db.read_sql(f"""SELECT of2.purchase_month AS month, SUM(oi.price) AS revenue, COUNT(DISTINCT of2.order_id) AS orders
                        FROM order_features of2 JOIN order_items oi ON oi.order_id = of2.order_id
                        WHERE of2.order_status NOT IN ('canceled','unavailable') AND of2.purchase_month BETWEEN '2017-01' AND '2018-08'
                        GROUP BY of2.purchase_month ORDER BY 1""")
    fig, ax = plt.subplots(figsize=(10, 4)); ax.plot(m.month, m.revenue / 1e3, marker="o"); ax.set_ylabel("Revenue (k BRL)")
    ax2 = ax.twinx(); ax2.bar(m.month, m.orders, alpha=.2, color="grey"); ax2.set_ylabel("Orders")
    ax.set_xticks(range(len(m))); ax.set_xticklabels(m.month, rotation=60); ax.set_title("Monthly revenue and orders (Jan 2017 - Aug 2018)")
    save("04_monthly_trend")

    # --- Categories / geography
    cat = db.read_sql(f"""SELECT p.product_category_name_english AS category, SUM(oi.price) AS revenue
                          FROM order_items oi JOIN products p ON p.product_id=oi.product_id JOIN orders o ON o.order_id=oi.order_id
                          WHERE {OK} GROUP BY 1 ORDER BY 2 DESC LIMIT 10""")
    plt.figure(figsize=(8, 5)); sns.barplot(y="category", x="revenue", data=cat, color="#4C72B0"); plt.title("Top 10 categories by revenue"); save("05_top_categories")

    st = sales.groupby("customer_state").agg(orders=("order_id", "count")).sort_values("orders", ascending=False).head(10).reset_index()
    plt.figure(figsize=(8, 4)); sns.barplot(x="customer_state", y="orders", data=st, color="#55A868"); plt.title("Orders by customer state (top 10)"); save("06_orders_by_state")

    pay = db.read_sql("SELECT payment_type, COUNT(*) n FROM payments GROUP BY 1 ORDER BY 2 DESC")
    plt.figure(figsize=(6, 4)); sns.barplot(x="payment_type", y="n", data=pay, color="#C44E52"); plt.title("Payment methods (payment records)"); save("07_payment_mix")

    # --- Bivariate: delivery vs satisfaction
    d = of.dropna(subset=["delivery_status", "review_score"])
    plt.figure(figsize=(6, 4)); sns.barplot(x="delivery_status", y="review_score", data=d, errorbar="ci"); plt.ylim(1, 5)
    plt.title("Average review score: on time vs delayed"); save("08_review_by_delivery_status")

    d = d.assign(delay_bucket=pd.cut(d.delivery_delay_days, [-200, -7, 0, 3, 7, 14, 300],
                 labels=["7+ days early", "0-7 early", "1-3 late", "4-7 late", "8-14 late", "14+ late"]))
    plt.figure(figsize=(8, 4)); sns.barplot(x="delay_bucket", y="review_score", data=d, color="#8172B2", errorbar=None)
    plt.title("Review score by delivery delay vs estimate"); plt.xticks(rotation=20); save("09_review_by_delay_bucket")

    # --- Multivariate: correlation
    num = of[["total_order_value", "freight_total", "item_count", "installments", "delivery_days", "delivery_delay_days", "review_score"]]
    plt.figure(figsize=(7, 6)); sns.heatmap(num.corr(), annot=True, fmt=".2f", cmap="coolwarm", center=0); plt.title("Correlation matrix"); save("10_correlation")

    # --- Customers
    c = db.read_sql("SELECT customer_order_count, customer_total_spending FROM customer_features")
    seg = c.assign(seg=c.customer_order_count.clip(upper=3).map({1: "1 order", 2: "2 orders", 3: "3+ orders"})).seg.value_counts()
    plt.figure(figsize=(5, 4)); sns.barplot(x=seg.index, y=seg.values, color="#CCB974"); plt.title("Customers by number of orders"); save("11_customer_orders")
    print("EDA figures saved to", FIG_DIR)


if __name__ == "__main__":
    main()
