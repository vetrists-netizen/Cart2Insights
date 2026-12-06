"""Steps 3-5: load raw Olist CSVs, run data-quality checks, clean and standardise."""
import pandas as pd
from config import RAW_DIR

FILES = {
    "customers": "olist_customers_dataset.csv",
    "geolocation": "olist_geolocation_dataset.csv",
    "order_items": "olist_order_items_dataset.csv",
    "payments": "olist_order_payments_dataset.csv",
    "reviews": "olist_order_reviews_dataset.csv",
    "orders": "olist_orders_dataset.csv",
    "products": "olist_products_dataset.csv",
    "sellers": "olist_sellers_dataset.csv",
    "category_translation": "product_category_name_translation.csv",
}
PRIMARY_KEYS = {
    "customers": ["customer_id"], "orders": ["order_id"], "products": ["product_id"],
    "sellers": ["seller_id"], "order_items": ["order_id", "order_item_id"],
    "payments": ["order_id", "payment_sequential"], "reviews": ["review_id", "order_id"],
    "category_translation": ["product_category_name"],
}


def load_raw() -> dict:
    return {k: pd.read_csv(RAW_DIR / f) for k, f in FILES.items()}


def quality_report(raw: dict) -> pd.DataFrame:
    """Step 4: shape, missing values, duplicates and primary-key uniqueness per table."""
    rows = []
    for name, df in raw.items():
        pk = PRIMARY_KEYS.get(name)
        rows.append({
            "table": name, "rows": len(df), "columns": df.shape[1],
            "missing_cells": int(df.isna().sum().sum()),
            "full_row_duplicates": int(df.duplicated().sum()),
            "pk": ",".join(pk) if pk else "none (no natural key)",
            "pk_duplicates": int(df.duplicated(subset=pk).sum()) if pk else None,
        })
    return pd.DataFrame(rows)


def dtype_report(raw: dict) -> pd.DataFrame:
    """Step 3: column names and data types for every table."""
    return pd.DataFrame([{"table": t, "column": c, "dtype": str(df[c].dtype), "missing": int(df[c].isna().sum())}
                         for t, df in raw.items() for c in df.columns])


OUTLIER_COLUMNS = {"order_items": ["price", "freight_value"], "payments": ["payment_value", "payment_installments"],
                   "products": ["product_weight_g", "product_length_cm", "product_height_cm", "product_width_cm"]}


def outlier_report(raw: dict) -> pd.DataFrame:
    """Step 4: potential outliers per numeric column using the 1.5 x IQR rule (reported, not removed:
    high prices/weights are genuine products, so they are kept for analysis)."""
    rows = []
    for table, cols in OUTLIER_COLUMNS.items():
        for c in cols:
            x = raw[table][c].dropna()
            q1, q3 = x.quantile([.25, .75]); iqr = q3 - q1
            n_out = int(((x < q1 - 1.5 * iqr) | (x > q3 + 1.5 * iqr)).sum())
            rows.append({"table": table, "column": c, "min": x.min(), "median": x.median(), "max": x.max(),
                         "outliers_iqr": n_out, "pct_outliers": round(100 * n_out / len(x), 2)})
    return pd.DataFrame(rows)


def clean(raw: dict) -> dict:
    d = {k: v.copy() for k, v in raw.items()}
    log = {}

    # ---- orders: parse timestamps, flag logically invalid records
    o = d["orders"]
    for c in [c for c in o.columns if c.endswith(("_timestamp", "_at", "_date"))]:
        o[c] = pd.to_datetime(o[c], errors="coerce")
    o["order_status"] = o["order_status"].str.strip().str.lower()
    bad = (o.order_status.eq("delivered") & o.order_delivered_customer_date.isna()) | \
          (o.order_delivered_customer_date < o.order_purchase_timestamp)
    log["invalid_orders_dropped"] = int(bad.sum())
    d["orders"] = o[~bad].drop_duplicates("order_id")

    # ---- customers / sellers: standardise text, zero-pad zip prefixes
    d["customers"]["customer_city"] = d["customers"]["customer_city"].str.strip().str.title()
    d["customers"]["customer_state"] = d["customers"]["customer_state"].str.strip().str.upper()
    d["customers"]["customer_zip_code_prefix"] = d["customers"]["customer_zip_code_prefix"].astype(str).str.zfill(5)
    d["sellers"]["seller_city"] = d["sellers"]["seller_city"].str.strip().str.title()
    d["sellers"]["seller_state"] = d["sellers"]["seller_state"].str.strip().str.upper()
    d["sellers"]["seller_zip_code_prefix"] = d["sellers"]["seller_zip_code_prefix"].astype(str).str.zfill(5)

    # ---- products: fix misspelt columns, translate categories, impute
    p = d["products"].rename(columns={"product_name_lenght": "product_name_length",
                                      "product_description_lenght": "product_description_length"})
    p = p.merge(d["category_translation"], on="product_category_name", how="left")
    p["product_category_name_english"] = (p["product_category_name_english"]
                                          .fillna(p["product_category_name"]).fillna("unknown")
                                          .str.replace("_", " ").str.title())
    for c in ["product_weight_g", "product_length_cm", "product_height_cm", "product_width_cm"]:
        p[c] = p[c].fillna(p[c].median())
    num0 = ["product_name_length", "product_description_length", "product_photos_qty"]
    p[num0] = p[num0].fillna(0)
    d["products"] = p

    # ---- order items / payments
    oi = d["order_items"]
    oi["shipping_limit_date"] = pd.to_datetime(oi["shipping_limit_date"], errors="coerce")
    d["order_items"] = oi[(oi.price > 0) & (oi.freight_value >= 0)]
    pay = d["payments"]
    log["payments_not_defined_dropped"] = int((pay.payment_type == "not_defined").sum())
    d["payments"] = pay[(pay.payment_type != "not_defined") & (pay.payment_value >= 0)]

    # ---- reviews: one review per order (latest) so order-level joins don't fan out
    r = d["reviews"]
    for c in ["review_creation_date", "review_answer_timestamp"]:
        r[c] = pd.to_datetime(r[c], errors="coerce")
    n0 = len(r)
    r = r.sort_values("review_answer_timestamp").drop_duplicates("order_id", keep="last").drop_duplicates("review_id")
    log["duplicate_reviews_dropped"] = n0 - len(r)
    r["review_comment_title"] = r["review_comment_title"].fillna("")
    r["review_comment_message"] = r["review_comment_message"].fillna("")
    d["reviews"] = r

    # ---- geolocation: collapse ~1M rows to one centroid per zip prefix
    g = d["geolocation"]
    g = g[g.geolocation_lat.between(-35, 6) & g.geolocation_lng.between(-75, -30)]  # inside Brazil
    g["geolocation_zip_code_prefix"] = g["geolocation_zip_code_prefix"].astype(str).str.zfill(5)
    d["geolocation"] = g.groupby("geolocation_zip_code_prefix").agg(
        geolocation_lat=("geolocation_lat", "mean"), geolocation_lng=("geolocation_lng", "mean"),
        geolocation_city=("geolocation_city", lambda s: s.mode().iat[0]),
        geolocation_state=("geolocation_state", lambda s: s.mode().iat[0])).reset_index()

    # ---- referential integrity
    ids = set(d["orders"].order_id)
    for t in ("order_items", "payments", "reviews"):
        d[t] = d[t][d[t].order_id.isin(ids)]
    d["order_items"] = d["order_items"][d["order_items"].product_id.isin(d["products"].product_id)
                                        & d["order_items"].seller_id.isin(d["sellers"].seller_id)]
    d["_log"] = log
    return d
