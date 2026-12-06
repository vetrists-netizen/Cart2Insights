"""Step 2: draw the ER diagram (docs/er_diagram.png). Arrows run centre-to-centre underneath the table boxes."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from config import ROOT

ROW, W = 0.42, 3.0
TABLES = {  # name: (left x, top y, columns)
    "customers": (0.3, 8.6, ["PK customer_id", "customer_unique_id", "zip_code_prefix", "city", "state"]),
    "orders": (4.0, 8.6, ["PK order_id", "FK customer_id", "order_status", "purchase_timestamp",
                          "delivered_customer_date", "estimated_delivery_date"]),
    "reviews": (7.7, 8.6, ["PK review_id", "FK order_id", "review_score", "comment_message"]),
    "payments": (7.7, 5.9, ["PK order_id + payment_sequential", "payment_type", "installments", "payment_value"]),
    "order_items": (4.0, 4.6, ["PK order_id + order_item_id", "FK product_id", "FK seller_id", "price", "freight_value"]),
    "products": (0.3, 4.6, ["PK product_id", "category_name", "category_name_english", "weight_g", "dimensions"]),
    "sellers": (7.7, 3.3, ["PK seller_id", "zip_code_prefix", "city", "state"]),
}
fig, ax = plt.subplots(figsize=(12, 8)); ax.set_xlim(0, 11.2); ax.set_ylim(0.3, 9.4); ax.axis("off")
centre = {}
for name, (x, top, cols) in TABLES.items():
    h = ROW * (len(cols) + 1); centre[name] = (x + W / 2, top - h / 2)
    ax.add_patch(Rectangle((x, top - h), W, h, fc="#F4F6F8", ec="#1F2A44", zorder=2))
    ax.add_patch(Rectangle((x, top - ROW), W, ROW, fc="#2A9D8F", ec="#1F2A44", zorder=3))
    ax.text(x + W / 2, top - ROW / 2, name, ha="center", va="center", color="white", fontweight="bold", zorder=4)
    for i, c in enumerate(cols):
        ax.text(x + 0.12, top - ROW * (i + 1.5), c, va="center", fontsize=9, zorder=4,
                fontweight="bold" if c.startswith(("PK", "FK")) else "normal")
for a, b, label in [("customers", "orders", "1 : N"), ("orders", "reviews", "1 : 1"), ("orders", "payments", "1 : N"),
                    ("orders", "order_items", "1 : N"), ("products", "order_items", "1 : N"), ("sellers", "order_items", "1 : N")]:
    (xa, ya), (xb, yb) = centre[a], centre[b]
    ax.annotate("", xy=(xb, yb), xytext=(xa, ya), zorder=1, arrowprops=dict(arrowstyle="-|>", color="#C0392B", lw=1.6, shrinkA=0, shrinkB=0))
    ax.text((xa + xb) / 2, (ya + yb) / 2, label, fontsize=9, color="#C0392B", ha="center", va="center", zorder=5,
            bbox=dict(fc="white", ec="none", pad=1.5))
ax.set_title("Cart2Insights: ER diagram (Olist schema; 1 : N = one-to-many)", fontsize=12, fontweight="bold")
out = ROOT / "docs" / "er_diagram.png"; plt.tight_layout(); plt.savefig(out, dpi=140); print("saved", out)
