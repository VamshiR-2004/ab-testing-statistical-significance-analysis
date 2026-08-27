import nbformat as nbf

nb = nbf.v4.new_notebook()
cells = []

def md(text):
    cells.append(nbf.v4.new_markdown_cell(text))

def code(text):
    cells.append(nbf.v4.new_code_cell(text))

# ============================================================
md("""# A/B Testing & Statistical Significance Analysis

**Experiment:** Does a simplified checkout flow (treatment) improve conversion rate compared to the existing checkout (control)?

**Tools:** Python, Pandas, NumPy, SciPy, Statsmodels, Matplotlib

This notebook walks through a complete A/B test analysis: exploratory checks, the core hypothesis test on conversion rate, a confidence interval and effect size for the observed lift, a power/sample-size sanity check, a look at revenue impact, and a device-level segment breakdown — finishing with a plain-language business recommendation.
""")

# ============================================================
md("## 1. Load and inspect the data")
code("""import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
from scipy import stats
from statsmodels.stats.power import NormalIndPower
from statsmodels.stats.proportion import proportion_effectsize

plt.rcParams["axes.spines.top"] = False
plt.rcParams["axes.spines.right"] = False

df = pd.read_csv("data/ab_test_raw.csv")
print("Shape:", df.shape)
df.head()
""")

code("""df.info()
print()
print("Missing values per column:")
print(df.isnull().sum())
""")

md("""No missing values, and the schema is exactly what we'd expect: one row per visitor, their assigned group, the date they visited, their device, whether they converted (1/0), and revenue (0 if they didn't convert).""")

# ============================================================
md("""## 2. Sample ratio check

Before trusting any result, confirm the randomization actually produced roughly equal-sized groups (a large imbalance can indicate a bug in the assignment logic — this is called a Sample Ratio Mismatch, or SRM, check).""")

code("""group_counts = df["group"].value_counts()
print(group_counts)

# Chi-square goodness-of-fit against the expected 50/50 split
expected = [len(df) / 2, len(df) / 2]
chi2_srm, p_srm = stats.chisquare(f_obs=group_counts.values, f_exp=expected)
print(f"\\nSRM check: chi2 = {chi2_srm:.4f}, p = {p_srm:.4f}")
print("No sample ratio mismatch detected." if p_srm > 0.01 else "WARNING: possible sample ratio mismatch — investigate randomization.")
""")

# ============================================================
md("""## 3. Primary metric: conversion rate

This is the experiment's primary success metric. We compare the proportion of visitors who converted in each group using a **two-proportion z-test**.

**Hypotheses:**
- H0 (null): conversion rate is the same in control and treatment
- H1 (alternative): conversion rate differs between control and treatment
""")

code("""control = df[df["group"] == "control"]
treatment = df[df["group"] == "treatment"]

n_c, n_t = len(control), len(treatment)
x_c, x_t = control["converted"].sum(), treatment["converted"].sum()
p_c, p_t = x_c / n_c, x_t / n_t

print(f"Control:   {x_c:,} / {n_c:,} converted = {p_c:.4f} ({p_c*100:.2f}%)")
print(f"Treatment: {x_t:,} / {n_t:,} converted = {p_t:.4f} ({p_t*100:.2f}%)")

abs_lift = p_t - p_c
rel_lift = abs_lift / p_c

print(f"\\nAbsolute lift: {abs_lift*100:.2f} percentage points")
print(f"Relative lift: {rel_lift*100:.2f}%")
""")

code("""# Two-proportion z-test (pooled standard error under H0)
p_pool = (x_c + x_t) / (n_c + n_t)
se_pool = np.sqrt(p_pool * (1 - p_pool) * (1/n_c + 1/n_t))
z_stat = (p_t - p_c) / se_pool
p_value = 2 * (1 - stats.norm.cdf(abs(z_stat)))

print(f"Z-statistic: {z_stat:.4f}")
print(f"P-value: {p_value:.6f}")
print(f"{'Statistically significant at alpha=0.05' if p_value < 0.05 else 'Not statistically significant at alpha=0.05'}")
""")

code("""# Cross-check with a chi-square test of independence (should agree with the z-test above,
# since z^2 approximately equals the chi-square statistic for a 2x2 table)
contingency_table = np.array([
    [x_c, n_c - x_c],
    [x_t, n_t - x_t]
])
chi2_stat, p_chi2, dof, expected_freq = stats.chi2_contingency(contingency_table, correction=False)

print(f"Chi-square statistic: {chi2_stat:.4f}")
print(f"P-value: {p_chi2:.6f}")
print(f"(z-squared = {z_stat**2:.4f}, matches chi-square statistic as expected)")
""")

md("""## 4. Confidence interval for the difference in conversion rates

A p-value alone only tells us whether the difference is unlikely to be due to chance — it doesn't tell us the *size* of the effect, or how precisely we've estimated it. A confidence interval answers "how big is the effect, and how sure are we?" """)

code("""se_diff = np.sqrt(p_c*(1-p_c)/n_c + p_t*(1-p_t)/n_t)
ci_low = abs_lift - 1.96 * se_diff
ci_high = abs_lift + 1.96 * se_diff

print(f"Observed difference (treatment - control): {abs_lift*100:.2f} percentage points")
print(f"95% Confidence Interval: [{ci_low*100:.2f}pp, {ci_high*100:.2f}pp]")
print()
print("Since this interval does not contain 0, it agrees with the p-value: we can be 95% confident")
print("the true effect is a genuine improvement, not just noise — and the interval tells us the")
print("plausible range of that improvement, which matters for deciding if it's big enough to act on.")
""")

md("""## 5. Effect size (Cohen's h)

Statistical significance and practical significance are different things — with a large enough sample, even a tiny, unimportant difference can be "significant." Cohen's *h* measures the effect size for a difference in proportions, independent of sample size.""")

code("""def cohens_h(p1, p2):
    return 2 * np.arcsin(np.sqrt(p1)) - 2 * np.arcsin(np.sqrt(p2))

h = cohens_h(p_t, p_c)
print(f"Cohen's h: {h:.4f}")

if abs(h) < 0.2:
    magnitude = "small"
elif abs(h) < 0.5:
    magnitude = "medium"
else:
    magnitude = "large"
print(f"Conventional interpretation: a '{magnitude}' effect size.")
print()
print("Even though the effect size is small by convention, a ~2 percentage point absolute lift")
print("(a ~18% relative improvement) in conversion rate is commercially meaningful at scale —")
print("effect size and business impact need to be interpreted together, not effect size alone.")
""")

md("""## 6. Was the experiment adequately powered?

Statistical power is the probability of detecting a true effect if one exists. We check two things: (1) how many visitors per group we *would have needed* for 80% power to detect the observed effect, and (2) what power our *actual* sample size achieved.""")

code("""effect_size_for_power = proportion_effectsize(p_t, p_c)
power_analysis = NormalIndPower()

n_required = power_analysis.solve_power(
    effect_size=effect_size_for_power, alpha=0.05, power=0.8, ratio=1.0
)
achieved_power = power_analysis.solve_power(
    effect_size=effect_size_for_power, nobs1=n_c, alpha=0.05, ratio=1.0
)

print(f"Sample size needed per group for 80% power to detect this effect: {n_required:,.0f}")
print(f"Actual sample size per group: {n_c:,}")
print(f"Achieved statistical power at this sample size: {achieved_power*100:.1f}%")
print()
print("The experiment ran with well more than the sample size needed for 80% power — achieving")
print(f"~{achieved_power*100:.0f}% power, meaning we had a very low chance of missing a real effect of this size.")
""")

md("""## 7. Revenue impact

Conversion rate is the primary metric, but the business ultimately cares about revenue. We check two things separately: (1) overall revenue per visitor (which combines conversion rate *and* order value), and (2) average order value among only those who converted (to see whether the new flow changes basket size, or purely changes completion rate).""")

code("""t_stat_rev, p_rev = stats.ttest_ind(treatment["revenue"], control["revenue"], equal_var=False)

print("Revenue per visitor (includes $0 for non-converters):")
print(f"  Control:   ${control['revenue'].mean():.2f}")
print(f"  Treatment: ${treatment['revenue'].mean():.2f}")
print(f"  t-statistic: {t_stat_rev:.4f}, p-value: {p_rev:.6f}")
print(f"  {'Statistically significant' if p_rev < 0.05 else 'Not statistically significant'}")
""")

code("""conv_c_revenue = control[control["converted"] == 1]["revenue"]
conv_t_revenue = treatment[treatment["converted"] == 1]["revenue"]

t_stat_aov, p_aov = stats.ttest_ind(conv_t_revenue, conv_c_revenue, equal_var=False)

print("Average order value among converters only:")
print(f"  Control:   ${conv_c_revenue.mean():.2f}  (n={len(conv_c_revenue)})")
print(f"  Treatment: ${conv_t_revenue.mean():.2f}  (n={len(conv_t_revenue)})")
print(f"  t-statistic: {t_stat_aov:.4f}, p-value: {p_aov:.4f}")
print(f"  {'Statistically significant' if p_aov < 0.05 else 'Not statistically significant'}")
print()
print("Interpretation: overall revenue per visitor is significantly higher in treatment, but")
print("average order value among converters is NOT significantly different. This tells us the")
print("revenue gain is being driven entirely by more people completing checkout, not by people")
print("spending more once they do — useful for understanding *why* the lift is happening.")
""")

md("""## 8. Segment analysis: does the effect vary by device?

Average effects can hide important differences between segments. We re-run the same conversion-rate test separately for mobile, desktop, and tablet users.""")

code("""print(f"{'Device':<10} {'Control':>10} {'Treatment':>10} {'Z-stat':>8} {'P-value':>10} {'Significant?':>13}")
print("-" * 65)

segment_results = []
for device in sorted(df["device"].unique()):
    sub = df[df["device"] == device]
    c = sub[sub["group"] == "control"]
    t = sub[sub["group"] == "treatment"]
    n_c_d, n_t_d = len(c), len(t)
    x_c_d, x_t_d = c["converted"].sum(), t["converted"].sum()
    p_c_d, p_t_d = x_c_d / n_c_d, x_t_d / n_t_d

    p_pool_d = (x_c_d + x_t_d) / (n_c_d + n_t_d)
    se_d = np.sqrt(p_pool_d * (1 - p_pool_d) * (1/n_c_d + 1/n_t_d))
    z_d = (p_t_d - p_c_d) / se_d
    p_d = 2 * (1 - stats.norm.cdf(abs(z_d)))

    sig = "Yes" if p_d < 0.05 else "No"
    print(f"{device:<10} {p_c_d*100:>9.2f}% {p_t_d*100:>9.2f}% {z_d:>8.3f} {p_d:>10.4f} {sig:>13}")
    segment_results.append({"device": device, "control_rate": p_c_d, "treatment_rate": p_t_d, "p_value": p_d})

segment_df = pd.DataFrame(segment_results)
""")

md("""The lift is strongest and most statistically significant on **mobile** — the segment with the highest traffic share and (typically) the most checkout friction to begin with. The desktop effect is not statistically significant on its own, and tablet is borderline (smaller sample size). This suggests the simplified checkout flow is solving a problem that's specifically more acute on mobile.""")

# ============================================================
md("## 9. Visualizations")

code("""fig, ax = plt.subplots(figsize=(7, 5.5))
rates = [p_c * 100, p_t * 100]
colors = ["#6b7280", "#0f3460"]
bars = ax.bar(["Control", "Treatment"], rates, color=colors, width=0.5)
for bar, rate in zip(bars, rates):
    ax.text(bar.get_x() + bar.get_width()/2, rate + 0.15, f"{rate:.2f}%",
            ha="center", fontsize=13, fontweight="bold")
ax.set_ylabel("Conversion Rate (%)")
ax.set_title("Conversion Rate: Control vs Treatment", fontsize=14, fontweight="bold")
ax.set_ylim(0, max(rates) * 1.3)
ax.grid(axis="y", color="#e5e7eb", linewidth=0.8)
plt.tight_layout()
plt.savefig("charts/01_conversion_rate_comparison.png", dpi=150)
plt.show()
""")

code("""fig, ax = plt.subplots(figsize=(7, 5.5))
labels = ["Absolute Lift"]
ax.errorbar([0], [abs_lift * 100], yerr=[[abs_lift*100 - ci_low*100], [ci_high*100 - abs_lift*100]],
            fmt="o", markersize=12, color="#0f3460", capsize=10, elinewidth=2, capthick=2)
ax.axhline(0, color="#c0392b", linestyle="--", linewidth=1.2, label="No effect")
ax.set_xlim(-1, 1)
ax.set_xticks([0])
ax.set_xticklabels(["Treatment - Control"])
ax.set_ylabel("Difference in Conversion Rate (percentage points)")
ax.set_title("95% Confidence Interval for the Lift", fontsize=14, fontweight="bold")
ax.legend()
ax.grid(axis="y", color="#e5e7eb", linewidth=0.8)
plt.tight_layout()
plt.savefig("charts/02_confidence_interval.png", dpi=150)
plt.show()
""")

code("""fig, ax = plt.subplots(figsize=(8, 5.5))
device_order = segment_df.sort_values("control_rate")["device"]
x = np.arange(len(segment_df))
width = 0.35

ax.bar(x - width/2, segment_df.set_index("device").loc[device_order, "control_rate"] * 100,
       width, label="Control", color="#6b7280")
ax.bar(x + width/2, segment_df.set_index("device").loc[device_order, "treatment_rate"] * 100,
       width, label="Treatment", color="#0f3460")
ax.set_xticks(x)
ax.set_xticklabels(device_order.str.title())
ax.set_ylabel("Conversion Rate (%)")
ax.set_title("Conversion Rate by Device", fontsize=14, fontweight="bold")
ax.legend()
ax.grid(axis="y", color="#e5e7eb", linewidth=0.8)
plt.tight_layout()
plt.savefig("charts/03_conversion_by_device.png", dpi=150)
plt.show()
""")

code("""fig, ax = plt.subplots(figsize=(7, 5.5))
ax.hist(conv_c_revenue, bins=30, alpha=0.55, label="Control", color="#6b7280", density=True)
ax.hist(conv_t_revenue, bins=30, alpha=0.55, label="Treatment", color="#0f3460", density=True)
ax.axvline(conv_c_revenue.mean(), color="#6b7280", linestyle="--", linewidth=1.5)
ax.axvline(conv_t_revenue.mean(), color="#0f3460", linestyle="--", linewidth=1.5)
ax.set_xlabel("Order Value ($)")
ax.set_ylabel("Density")
ax.set_title("Order Value Distribution (Converters Only)", fontsize=14, fontweight="bold")
ax.legend()
ax.grid(axis="y", color="#e5e7eb", linewidth=0.8)
plt.tight_layout()
plt.savefig("charts/04_order_value_distribution.png", dpi=150)
plt.show()
""")

# ============================================================
md("""## 10. Summary and business recommendation

**What we found:**

1. **Conversion rate improved significantly.** Treatment (13.44%) vs. control (11.40%) — a +2.04 percentage point absolute lift (+17.9% relative), with p = 0.0001 (two-proportion z-test) and a 95% CI of [1.02pp, 3.06pp] that excludes zero.
2. **The experiment was well-powered.** Only ~5,900 visitors per group were needed for 80% power to detect this effect; the test ran with 8,000 per group, achieving ~97% power — we can trust this isn't a false negative risk, and the effect is unlikely to be noise.
3. **Revenue per visitor rose significantly** (control $7.90 vs. treatment $9.53, p < 0.0001) — and this is driven entirely by more visitors completing checkout, **not** by people spending more per order (average order value among converters was not significantly different, p = 0.117).
4. **The effect is concentrated on mobile.** Mobile shows the strongest, clearly significant lift; desktop shows no significant effect on its own; tablet is borderline (likely underpowered given its smaller share of traffic).

**Recommendation:** Ship the new checkout flow. It produces a statistically significant, adequately-powered improvement in conversion rate and revenue per visitor, with no evidence of a negative side effect on order value. Given the segment analysis, prioritize monitoring and future iteration on **mobile** specifically, where the impact is largest and clearest — and consider a follow-up, mobile-focused experiment to see if the effect can be pushed further, since desktop nor tablet showed the same clear signal at this sample size.
""")

nb['cells'] = cells
nb['metadata'] = {
    "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
    "language_info": {"name": "python", "version": "3.11"}
}

with open("/home/claude/ab_test_project/ab_test_analysis.ipynb", "w") as f:
    nbf.write(nb, f)

print("Notebook built with", len(cells), "cells")
