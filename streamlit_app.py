"""Cart2Insights: interactive Streamlit dashboard connected to the SQL database.
Run:  streamlit run app/streamlit_app.py
"""
import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import db  # noqa: E402

st.set_page_config(page_title="Cart2Insights", page_icon="🛒", layout="wide")
VALID = "f.order_status NOT IN ('canceled','unavailable')"  # sales metrics exclude cancelled/unavailable orders


@st.cache_data(ttl=3600, show_spinner=False)
def run(query: str, params: tuple = ()) -> pd.DataFrame:
    return db.read_sql(query, dict(params))


# ---------------------------------------------------------------- sidebar filters
months = run("SELECT DISTINCT purchase_month FROM order_features WHERE purchase_month >= '2017-01' "
             "AND purchase_month <= '2018-08' ORDER BY 1")["purchase_month"].tolist()
states = run("SELECT DISTINCT customer_state FROM order_features ORDER BY 1")["customer_state"].tolist()
st.sidebar.title("🛒 Cart2Insights")
m_from, m_to = st.sidebar.select_slider("Purchase month range", options=months, value=(months[0], months[-1]))
sel_states = st.sidebar.multiselect("Customer state", states, default=[])
st.sidebar.caption("Data: Olist Brazilian e-commerce, 2016-2018. Revenue = item price (excl. freight).")

P = {"m_from": m_from, "m_to": m_to}
FILTER = "f.purchase_month BETWEEN :m_from AND :m_to"
if sel_states:
    keys = [f":s{i}" for i in range(len(sel_states))]
    FILTER += f" AND f.customer_state IN ({','.join(keys)})"
    P.update({f"s{i}": s for i, s in enumerate(sel_states)})
PARAMS = tuple(sorted(P.items()))


def q(sql: str) -> pd.DataFrame:
    """Run a query with the sidebar filters. Use {F} for the filter and {V} for the valid-order rule."""
    return run(sql.format(F=FILTER, V=VALID), PARAMS)


st.title("Cart2Insights: Decoding E-Commerce Performance")
tabs = st.tabs(["Business Overview", "Sales", "Customers", "Sellers & Products", "Delivery",
                "Customer Experience", "Insights"])

# ---------------------------------------------------------------- 1. overview
with tabs[0]:
    k = q("""SELECT COALESCE(SUM(oi.price),0) AS revenue, COUNT(DISTINCT f.order_id) AS orders,
                    COUNT(DISTINCT f.customer_unique_id) AS customers, COUNT(DISTINCT oi.seller_id) AS sellers
             FROM order_features f JOIN order_items oi ON oi.order_id = f.order_id
             WHERE {V} AND {F}""").iloc[0]
    rv = q("SELECT AVG(f.review_score) AS r FROM order_features f WHERE f.review_score IS NOT NULL AND {F}").iloc[0, 0]
    c = st.columns(6)
    c[0].metric("Total revenue", f"R$ {k.revenue:,.0f}")
    c[1].metric("Total orders", f"{int(k.orders):,}")
    c[2].metric("Total customers", f"{int(k.customers):,}")
    c[3].metric("Total sellers", f"{int(k.sellers):,}")
    c[4].metric("Avg order value", f"R$ {k.revenue / max(k.orders, 1):,.2f}")
    c[5].metric("Avg review score", f"{rv:.2f}" if pd.notna(rv) else "n/a")
    mon = q("""SELECT f.purchase_month AS month, SUM(oi.price) AS revenue FROM order_features f
               JOIN order_items oi ON oi.order_id = f.order_id WHERE {V} AND {F} GROUP BY 1 ORDER BY 1""")
    st.plotly_chart(px.area(mon, x="month", y="revenue", title="Revenue over time"))

# ---------------------------------------------------------------- 2. sales
with tabs[1]:
    a, b = st.columns(2)
    mon = q("""SELECT f.purchase_month AS month, SUM(oi.price) AS revenue, COUNT(DISTINCT f.order_id) AS orders
               FROM order_features f JOIN order_items oi ON oi.order_id = f.order_id WHERE {V} AND {F} GROUP BY 1 ORDER BY 1""")
    a.plotly_chart(px.line(mon, x="month", y="revenue", markers=True, title="Monthly revenue"))
    n_cat = b.slider("Categories to show", 5, 25, 10)
    cat = q("""SELECT p.product_category_name_english AS category, SUM(oi.price) AS revenue
               FROM order_items oi JOIN products p ON p.product_id = oi.product_id
               JOIN order_features f ON f.order_id = oi.order_id WHERE {V} AND {F}
               GROUP BY 1 ORDER BY 2 DESC LIMIT """ + str(int(n_cat)))
    b.plotly_chart(px.bar(cat.sort_values("revenue"), x="revenue", y="category", orientation="h",
                          title="Revenue by category"))
    a, b = st.columns(2)
    top = q("""SELECT oi.product_id, p.product_category_name_english AS category, COUNT(*) AS units,
                      ROUND(SUM(oi.price),2) AS revenue
               FROM order_items oi JOIN products p ON p.product_id = oi.product_id
               JOIN order_features f ON f.order_id = oi.order_id WHERE {V} AND {F}
               GROUP BY 1, 2 ORDER BY units DESC LIMIT 10""")
    a.subheader("Top-selling products (units)"); a.dataframe(top, hide_index=True)
    loc = q("""SELECT f.customer_state AS state, SUM(oi.price) AS revenue FROM order_features f
               JOIN order_items oi ON oi.order_id = f.order_id WHERE {V} AND {F} GROUP BY 1 ORDER BY 2 DESC""")
    b.plotly_chart(px.bar(loc, x="state", y="revenue", title="Sales by state"))

# ---------------------------------------------------------------- 3. customers
with tabs[2]:
    a, b = st.columns(2)
    dist = q("SELECT f.customer_state AS state, COUNT(DISTINCT f.customer_unique_id) AS customers "
             "FROM order_features f WHERE {F} GROUP BY 1 ORDER BY 2 DESC")
    a.plotly_chart(px.bar(dist, x="state", y="customers", title="Customers by state"))
    seg = q("""SELECT CASE WHEN cf.customer_order_count > 1 THEN 'Repeat' ELSE 'New / one-time' END AS segment,
                      COUNT(*) AS customers, AVG(cf.customer_total_spending) AS avg_spend
               FROM customer_features cf WHERE cf.customer_unique_id IN
                    (SELECT f.customer_unique_id FROM order_features f WHERE {F}) GROUP BY 1""")
    b.plotly_chart(px.pie(seg, names="segment", values="customers", hole=.5, title="Repeat vs new customers"))
    st.caption("Average spend per segment: " + " | ".join(f"{r.segment}: R$ {r.avg_spend:,.2f}" for r in seg.itertuples()))
    a, b = st.columns(2)
    sp = q("""SELECT cf.customer_total_spending AS spending FROM customer_features cf WHERE cf.customer_unique_id IN
              (SELECT f.customer_unique_id FROM order_features f WHERE {F})""")
    a.plotly_chart(px.histogram(sp[sp.spending < sp.spending.quantile(.99)], x="spending", nbins=50,
                                title="Customer spending (below 99th percentile)"))
    topc = q("""SELECT cf.customer_unique_id, cf.customer_order_count AS orders, ROUND(cf.customer_total_spending,2) AS spend
                FROM customer_features cf WHERE cf.customer_unique_id IN
                (SELECT f.customer_unique_id FROM order_features f WHERE {F}) ORDER BY spend DESC LIMIT 10""")
    b.subheader("Top 10 customers"); b.dataframe(topc, hide_index=True)

# ---------------------------------------------------------------- 4. sellers & products
with tabs[3]:
    min_orders = st.slider("Minimum orders per seller", 1, 200, 20)
    sel = q("""SELECT oi.seller_id, s.seller_state, SUM(oi.price) AS revenue, COUNT(DISTINCT f.order_id) AS orders,
                      AVG(f.review_score) AS avg_review
               FROM order_items oi JOIN sellers s ON s.seller_id = oi.seller_id
               JOIN order_features f ON f.order_id = oi.order_id WHERE {V} AND {F}
               GROUP BY 1, 2""")
    sel = sel[sel.orders >= min_orders]
    a, b = st.columns(2)
    t10 = sel.nlargest(10, "revenue")
    a.plotly_chart(px.bar(t10.assign(seller=t10.seller_id.str[:8]), x="seller", y="revenue", color="avg_review",
                          title="Top 10 sellers by revenue (colour = avg review)"))
    b.plotly_chart(px.scatter(sel, x="revenue", y="avg_review", size="orders", hover_name="seller_id",
                              title="Seller revenue vs rating", log_x=True))
    pc = q("""SELECT p.product_category_name_english AS category, SUM(oi.price) AS revenue, AVG(f.review_score) AS avg_review,
                     COUNT(*) AS units
              FROM order_items oi JOIN products p ON p.product_id = oi.product_id
              JOIN order_features f ON f.order_id = oi.order_id WHERE {V} AND {F}
              GROUP BY 1 HAVING COUNT(*) >= 100 ORDER BY revenue DESC""")
    st.plotly_chart(px.scatter(pc, x="revenue", y="avg_review", size="units", hover_name="category", log_x=True,
                               title="Category performance: revenue vs rating"))

# ---------------------------------------------------------------- 5. delivery
with tabs[4]:
    d = q("""SELECT AVG(f.delivery_days) AS avg_days, 100.0*AVG(f.is_late) AS pct_late FROM order_features f
             WHERE f.delivery_days IS NOT NULL AND {F}""").iloc[0]
    c = st.columns(2)
    c[0].metric("Average delivery time", f"{d.avg_days:.1f} days" if pd.notna(d.avg_days) else "n/a")
    c[1].metric("Delayed orders", f"{d.pct_late:.1f}%" if pd.notna(d.pct_late) else "n/a")
    a, b = st.columns(2)
    ot = q("SELECT f.delivery_status AS status, COUNT(*) AS orders FROM order_features f "
           "WHERE f.delivery_status IS NOT NULL AND {F} GROUP BY 1")
    a.plotly_chart(px.pie(ot, names="status", values="orders", title="On-time vs delayed"))
    bs = q("""SELECT f.customer_state AS state, AVG(f.delivery_days) AS avg_days, 100.0*AVG(f.is_late) AS pct_late,
                     COUNT(*) AS orders FROM order_features f WHERE f.delivery_days IS NOT NULL AND {F}
              GROUP BY 1 HAVING COUNT(*) >= 30 ORDER BY avg_days DESC""")
    b.plotly_chart(px.bar(bs, x="state", y="avg_days", color="pct_late", title="Delivery time by state (colour = % delayed)"))
    dr = q("""SELECT CASE WHEN f.delivery_delay_days <= 0 THEN '0 On time / early'
                   WHEN f.delivery_delay_days <= 3 THEN '1 Late 1-3 days'
                   WHEN f.delivery_delay_days <= 7 THEN '2 Late 4-7 days'
                   WHEN f.delivery_delay_days <= 14 THEN '3 Late 8-14 days' ELSE '4 Late 14+ days' END AS bucket,
                     AVG(f.review_score) AS avg_review, COUNT(*) AS orders
              FROM order_features f WHERE f.delivery_delay_days IS NOT NULL AND f.review_score IS NOT NULL AND {F}
              GROUP BY 1 ORDER BY 1""")
    st.plotly_chart(px.bar(dr, x="bucket", y="avg_review", text_auto=".2f", title="Delivery delay vs review score"))

# ---------------------------------------------------------------- 6. customer experience
with tabs[5]:
    a, b = st.columns(2)
    rd = q("SELECT ROUND(f.review_score) AS score, COUNT(*) AS reviews FROM order_features f "
           "WHERE f.review_score IS NOT NULL AND {F} GROUP BY 1 ORDER BY 1")
    a.plotly_chart(px.bar(rd, x="score", y="reviews", title="Review score distribution"))
    rs = q("SELECT f.delivery_status AS status, AVG(f.review_score) AS avg_review FROM order_features f "
           "WHERE f.delivery_status IS NOT NULL AND f.review_score IS NOT NULL AND {F} GROUP BY 1")
    b.plotly_chart(px.bar(rs, x="status", y="avg_review", text_auto=".2f", title="Rating vs delivery performance"))
    rc = q("""SELECT p.product_category_name_english AS category, AVG(f.review_score) AS avg_review, COUNT(DISTINCT f.order_id) AS orders
              FROM order_items oi JOIN products p ON p.product_id = oi.product_id
              JOIN order_features f ON f.order_id = oi.order_id WHERE f.review_score IS NOT NULL AND {F}
              GROUP BY 1 HAVING COUNT(DISTINCT f.order_id) >= 100 ORDER BY avg_review""")
    st.plotly_chart(px.bar(rc, x="avg_review", y="category", orientation="h", height=700,
                           title="Average review by category (100+ orders)"))

# ---------------------------------------------------------------- 7. insights
with tabs[6]:
    insights_file = Path(__file__).resolve().parents[1] / "docs" / "business_insights.md"
    st.markdown(insights_file.read_text() if insights_file.exists() else "Run the analysis to generate insights.")
