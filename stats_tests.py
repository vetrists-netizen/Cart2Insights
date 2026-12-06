"""Step 9: hypothesis tests. Hypothesis -> test -> assumptions -> p-value -> decision -> business insight."""
import json
import numpy as np, pandas as pd
from scipy import stats
import db
from config import ROOT

ALPHA = 0.05
results = {}


def ttest_delivery_vs_review():
    df = db.read_sql("""SELECT delivery_status, review_score FROM order_features
                        WHERE delivery_status IS NOT NULL AND review_score IS NOT NULL""")
    late, ontime = (df[df.delivery_status == s].review_score for s in ("Delayed", "On Time"))
    lev = stats.levene(late, ontime)
    t = stats.ttest_ind(late, ontime, equal_var=lev.pvalue > ALPHA, alternative="less")  # H1: delayed < on-time
    mw = stats.mannwhitneyu(late, ontime, alternative="less")  # robustness: ordinal 1-5 scores aren't normal
    pooled = np.sqrt(((len(late) - 1) * late.var() + (len(ontime) - 1) * ontime.var()) / (len(late) + len(ontime) - 2))
    d = (late.mean() - ontime.mean()) / pooled
    rng = np.random.default_rng(42)
    shap = [stats.shapiro(rng.choice(g.values, 5000, replace=False)).pvalue for g in (late, ontime)]
    results["ttest"] = dict(hypotheses="H0: mean review score (delayed) >= mean (on-time); H1: delayed < on-time (one-sided)",
                            shapiro_p_late=shap[0], shapiro_p_ontime=shap[1], n_late=len(late), n_ontime=len(ontime), mean_late=late.mean(), mean_ontime=ontime.mean(),
                            levene_p=lev.pvalue, equal_var=bool(lev.pvalue > ALPHA), t_stat=t.statistic, p_value=t.pvalue,
                            mannwhitney_p=mw.pvalue, cohens_d=d, reject_h0=bool(t.pvalue < ALPHA))


def anova_category_vs_value(min_orders=200):
    # one category per order = category of its highest-priced item, so each order appears once
    df = db.read_sql("""
        WITH ranked AS (
          SELECT oi.order_id, p.product_category_name_english AS category, f.total_order_value,
                 ROW_NUMBER() OVER (PARTITION BY oi.order_id ORDER BY oi.price DESC) AS rn
          FROM order_items oi JOIN products p ON p.product_id = oi.product_id
          JOIN order_features f ON f.order_id = oi.order_id
          WHERE f.order_status NOT IN ('canceled','unavailable'))
        SELECT category, total_order_value FROM ranked WHERE rn = 1""")
    keep = df.category.value_counts()
    df = df[df.category.isin(keep[keep >= min_orders].index)]
    groups = [g.total_order_value.values for _, g in df.groupby("category")]
    lev = stats.levene(*groups)
    f_stat, p = stats.f_oneway(*groups)
    k = stats.kruskal(*groups)
    log_groups = [np.log1p(g) for g in groups]
    f_log, p_log = stats.f_oneway(*log_groups)
    ss_b = sum(len(g) * (g.mean() - df.total_order_value.mean()) ** 2 for g in groups)
    eta2 = ss_b / ((df.total_order_value - df.total_order_value.mean()) ** 2).sum()
    means = df.groupby("category").total_order_value.agg(["count", "mean", "median"]).sort_values("mean", ascending=False)
    results["anova"] = dict(hypotheses="H0: mean order value is equal across all product categories; H1: at least one category mean differs",
                            n_categories=len(groups), n_orders=len(df), levene_p=lev.pvalue, f_stat=f_stat, p_value=p,
                            f_stat_log=f_log, p_value_log=p_log, kruskal_p=k.pvalue, eta_squared=eta2,
                            highest=means.index[0], highest_mean=means["mean"].iloc[0],
                            lowest=means.index[-1], lowest_mean=means["mean"].iloc[-1], reject_h0=bool(p < ALPHA))
    means.round(2).to_csv(ROOT / "reports" / "anova_category_means.csv")


def chi_square_payment_vs_status():
    df = db.read_sql("""SELECT payment_type, order_status FROM order_features
                        WHERE payment_type IS NOT NULL AND payment_type != 'not_defined'""")
    df["status_grp"] = df.order_status.where(df.order_status.isin(["delivered", "shipped", "canceled"]), "other")
    ct = pd.crosstab(df.payment_type, df.status_grp)
    chi2, p, dof, expected = stats.chi2_contingency(ct)
    n = ct.values.sum()
    v = np.sqrt(chi2 / (n * (min(ct.shape) - 1)))
    cancel_rate = (ct["canceled"] / ct.sum(axis=1) * 100).round(2).to_dict()
    results["chi2"] = dict(hypotheses="H0: payment method and order status are independent; H1: they are associated",
                           n=int(n), chi2=chi2, dof=int(dof), p_value=p, cramers_v=v,
                           min_expected=float(expected.min()), cells_below_5=int((expected < 5).sum()),
                           cancel_rate_pct=cancel_rate, reject_h0=bool(p < ALPHA))
    ct.to_csv(ROOT / "reports" / "chi2_contingency.csv")


def main():
    ttest_delivery_vs_review(); anova_category_vs_value(); chi_square_payment_vs_status()
    out = ROOT / "reports" / "statistical_results.json"
    out.write_text(json.dumps(results, indent=2, default=float))
    print(json.dumps(results, indent=2, default=float))


if __name__ == "__main__":
    main()
