"""Step 6: create the database from sql/schema.sql and load the cleaned data (SQLAlchemy)."""
import pandas as pd
from sqlalchemy import create_engine, text
from config import ROOT, get_db_url

LOAD_ORDER = ["geolocation", "customers", "sellers", "products", "orders", "order_items",
              "payments", "reviews", "order_features", "customer_features", "seller_features"]


def get_engine():
    engine = create_engine(get_db_url(), pool_pre_ping=True)
    if engine.dialect.name == "sqlite":  # SQLite needs FK enforcement switched on
        from sqlalchemy import event
        event.listen(engine, "connect", lambda c, _: c.execute("PRAGMA foreign_keys=ON"))
    return engine


def create_schema(engine):
    statements = [s.strip() for s in (ROOT / "sql" / "schema.sql").read_text().split(";") if s.strip()]
    with engine.begin() as conn:
        for stmt in statements:
            conn.execute(text(stmt))


def load_tables(engine, tables: dict):
    for name in LOAD_ORDER:
        df = tables[name]
        df.to_sql(name, engine, if_exists="append", index=False, chunksize=5000)
        print(f"  loaded {name:<18}{len(df):>8,} rows")


def verify(engine):
    with engine.connect() as conn:
        counts = {t: conn.execute(text(f"SELECT COUNT(*) FROM {t}")).scalar() for t in LOAD_ORDER}
        orphans = conn.execute(text(
            "SELECT COUNT(*) FROM order_items oi LEFT JOIN orders o ON o.order_id = oi.order_id "
            "WHERE o.order_id IS NULL")).scalar()
    print("  row counts:", counts, "| orphan order_items:", orphans)
    return counts


_ENGINE = None


def read_sql(query: str, params=None) -> pd.DataFrame:
    """Run a query against the project database and return a DataFrame."""
    global _ENGINE
    if _ENGINE is None:
        _ENGINE = get_engine()
    return pd.read_sql(text(query), _ENGINE, params=params)
