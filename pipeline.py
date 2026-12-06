"""End-to-end pipeline: raw CSV -> quality report -> clean -> features -> SQL database."""
import clean, features, db
from config import ROOT


def main():
    print("1/4 Loading raw data"); raw = clean.load_raw()
    qr = clean.quality_report(raw); print(qr.to_string(index=False))
    (ROOT / "reports").mkdir(exist_ok=True); qr.to_csv(ROOT / "reports" / "data_quality_report.csv", index=False)
    clean.dtype_report(raw).to_csv(ROOT / "reports" / "dtype_report.csv", index=False)
    outl = clean.outlier_report(raw); outl.to_csv(ROOT / "reports" / "outlier_report.csv", index=False); print(outl.to_string(index=False))
    print("2/4 Cleaning"); d = clean.clean(raw); print("  cleaning log:", d["_log"])
    print("3/4 Feature engineering"); f = features.build_features(d)
    tables = {k: v for k, v in d.items() if not k.startswith("_") and k != "category_translation"}
    tables.update(f)
    print("4/4 Loading into database"); eng = db.get_engine(); db.create_schema(eng); db.load_tables(eng, tables); db.verify(eng)


if __name__ == "__main__":
    main()
