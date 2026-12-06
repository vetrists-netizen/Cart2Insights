## Business insights and recommendations
*Format: Observation → Interpretation → Business impact → Recommendation. Figures are from the cleaned Olist data (Sep 2016 – Oct 2018); revenue = item price, excluding freight, and excludes cancelled/unavailable orders.*

### 1. Late delivery is the strongest driver of unhappy customers
- **Observation:** Delayed orders average **2.56** stars vs **4.30** for on-time orders; **54%** of delayed orders get a 1–2 star review vs **9%** on time (Welch t-test p < 0.001, Cohen's d ≈ -1.45, a very large effect). Satisfaction collapses once an order is 4+ days late (2.3 stars) and bottoms out at about 1.7 stars beyond 8 days.
- **Interpretation:** Customers judge delivery against the promised date, not against absolute speed. Orders arriving a week early score 4.32.
- **Impact:** Only 8.1% of delivered orders are late, but they generate a disproportionate share of negative reviews.
- **Recommendation:** Pad delivery estimates in slow regions, and alert customers and sellers proactively once an order is at risk of passing its estimate.

### 2. Geography: sales are concentrated in the southeast, service problems in the north-east
- **Observation:** São Paulo, Rio de Janeiro and Minas Gerais generate **63%** of revenue (SP alone 38%). Alagoas (24% delayed, 24.5 days average) and Maranhão (20% delayed) have the worst delivery performance among states with 100+ orders.
- **Interpretation:** Logistics reach, not demand, limits the north-east.
- **Impact:** Delay-driven bad reviews cluster in under-served regions that could otherwise grow.
- **Recommendation:** Open regional fulfilment partnerships or carrier SLAs for the north-east, and recruit sellers closer to those customers.

### 3. Growth plateaued after the November 2017 peak
- **Observation:** Monthly revenue rose from about R$120k (Jan 2017) to about R$1.0M in November 2017 (Black Friday), then settled at R$840–990k per month through August 2018.
- **Interpretation:** Growth came from the 2017 ramp-up and seasonal promotion; 2018 shows a plateau, not continued expansion.
- **Impact:** Without new levers the business will track seasonality only.
- **Recommendation:** Plan inventory and logistics capacity for November, and invest in retention and new categories to break the plateau.

### 4. Retention is the biggest untapped opportunity
- **Observation:** Only **3.1%** of customers ordered more than once, yet repeat customers spend **R$306** on average vs **R$160** for one-time buyers.
- **Interpretation:** Olist behaves like a one-off marketplace; customers rarely come back.
- **Impact:** Even a modest lift in repeat rate would materially raise revenue per acquired customer.
- **Recommendation:** Post-purchase email/voucher journeys, loyalty rewards, and targeting repeat-prone categories. Ensure the first order is on time, since a bad first delivery likely kills the second purchase.

### 5. Category mix and spend
- **Observation:** Health & Beauty (9.3%), Watches & Gifts (8.9%) and Bed, Bath & Table (7.7%) lead revenue. Average order value differs significantly across categories (ANOVA p < 0.001), but category explains only about **5%** of the variance (η² ≈ 0.05). Big-ticket categories such as Home Appliances 2 average R$524 per order vs about R$81 for Electronics.
- **Interpretation:** Statistically significant but practically modest: order value depends on many things besides category.
- **Impact:** Category matters for merchandising and promotion strategy, but is not a sufficient predictor of basket size.
- **Recommendation:** Use bundles and free-shipping thresholds in low-AOV categories. Office Furniture (3.49 stars, lowest among large categories) needs a quality and delivery review (bulky items).

### 6. Payments: credit card dominates, vouchers carry cancellation risk
- **Observation:** Credit cards account for **78%** of payment value (about 3.5 instalments on average) and boleto for 18%. Payment method and order status are significantly associated (χ² = 393, p < 0.001) but the effect is weak (Cramér's V = 0.04). Voucher orders are cancelled **4.0%** of the time vs about 0.5% for cards and boleto.
- **Interpretation:** The association is driven mainly by voucher payments.
- **Impact:** Small in volume (2% of value), but a recurring leak.
- **Recommendation:** Investigate voucher validation and stock-check flows; keep instalment options visible, as they support larger baskets.

### 7. Seller concentration
- **Observation:** The top 10% of sellers generate **67.5%** of revenue; the single largest seller is only about 1.7% of the total.
- **Interpretation:** A healthy long tail but a heavy dependence on a core group of high-volume sellers.
- **Impact:** Quality problems at a handful of large sellers would hit revenue and ratings.
- **Recommendation:** Monitor top sellers' on-time rates and reviews (the scatter in the dashboard flags high-revenue, low-rating sellers) and apply seller-level service-quality programmes.

### 8. Freight is a meaningful cost to the customer
- **Observation:** Freight adds roughly **17%** on top of item value.
- **Recommendation:** Test free-shipping thresholds and regional carrier negotiations, especially for low-AOV orders where freight is a large share of the basket.
