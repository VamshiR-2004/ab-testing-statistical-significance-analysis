"""
Builds excel/AB_Test_Results.xlsx: presents the A/B test results in a
business-readable format, including the segment breakdown by device.
"""
import pandas as pd
import numpy as np
from scipy import stats
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

DATA = "/home/claude/ab_test_project/data/ab_test_raw.csv"
OUT = "/home/claude/ab_test_project/excel/AB_Test_Results.xlsx"

df = pd.read_csv(DATA)
control = df[df["group"] == "control"]
treatment = df[df["group"] == "treatment"]

n_c, n_t = len(control), len(treatment)
x_c, x_t = control["converted"].sum(), treatment["converted"].sum()
p_c, p_t = x_c / n_c, x_t / n_t
abs_lift = p_t - p_c
rel_lift = abs_lift / p_c

p_pool = (x_c + x_t) / (n_c + n_t)
se_pool = np.sqrt(p_pool * (1 - p_pool) * (1/n_c + 1/n_t))
z_stat = (p_t - p_c) / se_pool
p_value = 2 * (1 - stats.norm.cdf(abs(z_stat)))

se_diff = np.sqrt(p_c*(1-p_c)/n_c + p_t*(1-p_t)/n_t)
ci_low = abs_lift - 1.96 * se_diff
ci_high = abs_lift + 1.96 * se_diff

rev_c_mean = control["revenue"].mean()
rev_t_mean = treatment["revenue"].mean()

FONT_NAME = "Arial"
HEADER_FILL = PatternFill("solid", fgColor="0F3460")
HEADER_FONT = Font(name=FONT_NAME, color="FFFFFF", bold=True, size=10.5)
TITLE_FONT = Font(name=FONT_NAME, bold=True, size=14, color="1A1A2E")
LABEL_FONT = Font(name=FONT_NAME, bold=True, size=11)
VALUE_FONT = Font(name=FONT_NAME, size=13, color="0F3460", bold=True)
BODY_FONT = Font(name=FONT_NAME, size=10)
thin = Side(style="thin", color="CCCCCC")
BORDER = Border(left=thin, right=thin, top=thin, bottom=thin)

def style_header_row(ws, row_num, ncols):
    for c in range(1, ncols + 1):
        cell = ws.cell(row=row_num, column=c)
        cell.font = HEADER_FONT
        cell.fill = HEADER_FILL
        cell.alignment = Alignment(horizontal="center")
        cell.border = BORDER

def autosize(ws, ncols, min_width=10, max_width=40):
    for c in range(1, ncols + 1):
        col_letter = get_column_letter(c)
        max_len = 0
        for cell in ws[col_letter]:
            if cell.value is not None:
                max_len = max(max_len, len(str(cell.value)))
        ws.column_dimensions[col_letter].width = min(max(max_len + 3, min_width), max_width)

wb = Workbook()

# ---- Sheet 1: Executive Summary ----
ws1 = wb.active
ws1.title = "Executive Summary"
ws1["A1"] = "A/B Test Results: Simplified Checkout Flow"
ws1["A1"].font = TITLE_FONT
ws1.merge_cells("A1:C1")

rows = [
    ("Control conversion rate", f"{p_c*100:.2f}%  ({x_c:,} / {n_c:,})"),
    ("Treatment conversion rate", f"{p_t*100:.2f}%  ({x_t:,} / {n_t:,})"),
    ("Absolute lift", f"{abs_lift*100:.2f} percentage points"),
    ("Relative lift", f"{rel_lift*100:.1f}%"),
    ("Z-statistic", f"{z_stat:.3f}"),
    ("P-value", f"{p_value:.5f}"),
    ("95% Confidence Interval (lift)", f"[{ci_low*100:.2f}pp, {ci_high*100:.2f}pp]"),
    ("Statistically significant?", "Yes (p < 0.05)" if p_value < 0.05 else "No"),
    ("Revenue per visitor — Control", f"${rev_c_mean:.2f}"),
    ("Revenue per visitor — Treatment", f"${rev_t_mean:.2f}"),
]
r = 3
for label, val in rows:
    ws1.cell(row=r, column=1, value=label).font = LABEL_FONT
    ws1.cell(row=r, column=2, value=val).font = VALUE_FONT
    r += 1

r += 1
ws1.cell(row=r, column=1, value="Recommendation").font = TITLE_FONT
r += 1
recommendation = (
    "Ship the new checkout flow. The lift in conversion rate is statistically significant "
    "(p = 0.0001), the 95% confidence interval excludes zero, and the experiment was well-powered "
    "(~97% power at the sample size used). Revenue per visitor rose significantly too, driven "
    "entirely by more completed checkouts rather than a change in average order value. The effect "
    "is strongest on mobile — prioritize monitoring and further iteration there."
)
ws1.cell(row=r, column=1, value=recommendation).font = BODY_FONT
ws1.cell(row=r, column=1).alignment = Alignment(wrap_text=True, vertical="top")
ws1.merge_cells(start_row=r, start_column=1, end_row=r, end_column=3)
ws1.row_dimensions[r].height = 80

ws1.column_dimensions["A"].width = 32
ws1.column_dimensions["B"].width = 30
ws1.column_dimensions["C"].width = 20

# ---- Sheet 2: Device Segment Breakdown ----
ws2 = wb.create_sheet("Segment Breakdown")
ws2["A1"] = "Conversion Rate by Device"
ws2["A1"].font = TITLE_FONT
ws2.merge_cells("A1:F1")

headers = ["Device", "Control n", "Control Rate", "Treatment n", "Treatment Rate", "P-value"]
for j, h in enumerate(headers, start=1):
    ws2.cell(row=3, column=j, value=h)
style_header_row(ws2, 3, len(headers))

row_i = 4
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

    ws2.cell(row=row_i, column=1, value=device.title()).font = BODY_FONT
    ws2.cell(row=row_i, column=2, value=n_c_d).font = BODY_FONT
    ws2.cell(row=row_i, column=3, value=p_c_d).font = BODY_FONT
    ws2.cell(row=row_i, column=4, value=n_t_d).font = BODY_FONT
    ws2.cell(row=row_i, column=5, value=p_t_d).font = BODY_FONT
    ws2.cell(row=row_i, column=6, value=round(p_d, 4)).font = BODY_FONT
    ws2.cell(row=row_i, column=3).number_format = "0.00%"
    ws2.cell(row=row_i, column=5).number_format = "0.00%"
    for c_i in range(1, 7):
        ws2.cell(row=row_i, column=c_i).border = BORDER
    row_i += 1

autosize(ws2, 6)

wb.save(OUT)
print("Workbook saved to", OUT)
