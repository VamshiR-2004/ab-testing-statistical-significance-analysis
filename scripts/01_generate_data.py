"""
Generates synthetic A/B test data: an e-commerce checkout experiment testing
a new "simplified checkout flow" (treatment) against the existing checkout
(control), measuring conversion (did the user complete a purchase) and
revenue per converted user.

Baked-in ground truth (for realism, not shown to the "analyst"):
  - True control conversion rate:   11.5%
  - True treatment conversion rate: 13.2%   (a genuine, modest uplift)
  - Treatment also has a very slightly higher average order value
This gives a realistic small-to-moderate effect size, not an obvious
slam-dunk result — closer to a real experiment than a toy example.
"""
import numpy as np
import pandas as pd
from datetime import datetime, timedelta

np.random.seed(42)

N_PER_GROUP = 8000
START_DATE = datetime(2024, 3, 1)
TEST_DAYS = 21

TRUE_CONTROL_RATE = 0.115
TRUE_TREATMENT_RATE = 0.132

rows = []
user_id = 100000

for group, true_rate, aov_mean, aov_sd in [
    ("control", TRUE_CONTROL_RATE, 68.0, 22.0),
    ("treatment", TRUE_TREATMENT_RATE, 71.5, 23.0),
]:
    for _ in range(N_PER_GROUP):
        user_id += 1
        day_offset = np.random.randint(0, TEST_DAYS)
        visit_date = START_DATE + timedelta(days=int(day_offset))
        device = np.random.choice(["mobile", "desktop", "tablet"], p=[0.58, 0.35, 0.07])

        converted = np.random.random() < true_rate
        revenue = 0.0
        if converted:
            revenue = max(5, np.random.normal(aov_mean, aov_sd))
            revenue = round(revenue, 2)

        rows.append({
            "user_id": user_id,
            "group": group,
            "visit_date": visit_date.strftime("%Y-%m-%d"),
            "device": device,
            "converted": int(converted),
            "revenue": revenue,
        })

df = pd.DataFrame(rows)
df = df.sample(frac=1, random_state=7).reset_index(drop=True)
df.to_csv("/home/claude/ab_test_project/data/ab_test_raw.csv", index=False)

print("Shape:", df.shape)
print(df.groupby("group")["converted"].agg(["count", "sum", "mean"]))
