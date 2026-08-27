# A/B Testing & Statistical Significance Analysis

**Tools:** Python &middot; Pandas &middot; NumPy &middot; SciPy &middot; Statsmodels &middot; Matplotlib

## Project Overview

An A/B test analysis evaluating whether a **simplified checkout flow**
(treatment) improves conversion rate compared to the existing checkout
(control), using 16,000 simulated visitor sessions (8,000 per group). The
analysis covers the full standard A/B testing workflow: a sample-ratio
mismatch check, hypothesis testing on the primary metric, a confidence
interval and effect size for the observed lift, a statistical power check,
secondary revenue-impact analysis, and a device-level segment breakdown —
finishing with a plain-language business recommendation.

## Files in this project

| File | Description |
|---|---|
| `data/ab_test_raw.csv` | Simulated experiment data: 16,000 rows (user_id, group, visit_date, device, converted, revenue) |
| `ab_test_analysis.ipynb` | The full analysis notebook, executed with real outputs and charts embedded |
| `charts/` | The 4 saved visualizations (conversion rate comparison, confidence interval, device breakdown, order value distribution) |
| `excel/AB_Test_Results.xlsx` | Executive summary + device segment breakdown, formatted for a business audience |
| `scripts/01_generate_data.py` | Generates the simulated experiment data |
| `scripts/02_build_notebook.py` | Builds the analysis notebook programmatically |
| `scripts/03_build_excel.py` | Builds the Excel summary report |

## Methodology

1. **Sample ratio mismatch (SRM) check** — confirms the ~50/50 group split wasn't corrupted by an assignment bug, using a chi-square goodness-of-fit test, before trusting any downstream result.
2. **Two-proportion z-test** on the primary metric (conversion rate), cross-checked against a chi-square test of independence (the two agree, as expected — z² ≈ χ² for a 2×2 table).
3. **95% confidence interval** for the difference in conversion rates — because a p-value alone tells you *whether* an effect is likely real, not *how large* it is.
4. **Cohen's h** effect size — to separate statistical significance from practical/business significance, since with a large enough sample even a trivial difference can be "significant."
5. **Power analysis** — checks the sample size actually used against the sample size that would have been required for 80% power, and reports the power actually achieved.
6. **Revenue impact**, split into two separate questions: (a) does overall revenue per visitor change, and (b) does average order value change *among people who convert* — to understand whether a lift is driven by more conversions or bigger baskets.
7. **Device segment breakdown** — re-running the core test separately for mobile/desktop/tablet, since an average effect can hide important differences between segments.

## Key Findings

1. **Conversion rate improved significantly**: 11.40% (control) → 13.44% (treatment), a **+2.04 percentage point** absolute lift (**+17.9%** relative), z = 3.91, **p = 0.0001**. The 95% CI for the lift is **[1.02pp, 3.06pp]** — comfortably excluding zero.
2. **The experiment was well-powered**: only ~5,900 visitors per group were needed for 80% power to detect this effect; the test ran with 8,000 per group, achieving **~97% power**.
3. **Revenue per visitor rose significantly** ($7.90 → $9.53, p < 0.0001) — but average order value among converters was **not** significantly different (p = 0.117). The revenue gain is driven entirely by more people completing checkout, not by people spending more per order.
4. **The effect is concentrated on mobile.** Mobile shows a strong, clearly significant lift (p < 0.0001); desktop shows no significant effect on its own (p = 0.625); tablet is borderline (p = 0.081, smaller sample).
5. **Recommendation:** Ship the new checkout flow. The result is statistically significant, well-powered, and free of an obvious negative side effect on order value — with mobile as the clear priority segment for further iteration and monitoring.

## How to run this analysis

```bash
pip install pandas numpy scipy statsmodels matplotlib
python scripts/01_generate_data.py     # generates the simulated data
jupyter notebook ab_test_analysis.ipynb   # open and run, or view as already executed
```

## CV Bullet Points (for reference)

- Conducted A/B testing to evaluate the impact of a new strategy on conversion rates across control and treatment groups.
- Applied hypothesis testing, p-values, confidence intervals, and statistical significance analysis to evaluate experiment results.
- Visualized experimental outcomes and translated statistical findings into clear, data-driven business recommendations.
