"""
Draw the six dashboard charts (plus the page 2 weekday chart) from the SQL views.
Output: images/dashboard/*.png, sized for a three-column card layout.
Palette: indigo (core), lavender (tone), amber (alert only). Text near black.
"""
from __future__ import annotations

from pathlib import Path

import duckdb
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402

# Public Sans (converted from @fontsource/public-sans); falls back to the default font if missing
PUBLIC_SANS = Path(__file__).resolve().parent.parent / "assets" / "fonts"
for _f in PUBLIC_SANS.glob("*.ttf"):
    font_manager.fontManager.addfont(str(_f))
import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "images" / "dashboard"
OUT.mkdir(parents=True, exist_ok=True)
con = duckdb.connect(str(ROOT / "data" / "hospital.duckdb"), read_only=True)

INDIGO, LAV, AMBER, INK = "#3E2F6B", "#C9C1E3", "#C7801A", "#1A1A1A"
plt.rcParams.update({"font.family": ["Public Sans Thin", "DejaVu Sans"], "font.size": 10, "text.color": INK,
                     "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK})
FIG = (5.4, 2.6)
DOC = {"ANCHOR": "Permanent", "LOCUM": "Locum", "FLOATING": "Floating"}
ORDER = ["Morning peak", "Midday", "Afternoon", "Evening"]
ORDER_LABELS = ["Morning\npeak", "Midday", "Afternoon", "Evening"]


def spines(ax, keep=("bottom",)):
    for s in ("top", "right", "left", "bottom"):
        ax.spines[s].set_visible(s in keep)


def save(fig, name):
    fig.tight_layout()
    fig.savefig(OUT / ("clinic_" + name), dpi=180, facecolor="white")
    plt.close(fig)


# 1. Arrivals by hour, with share waiting over an hour -----------------------------------
df = con.execute("SELECT hour_key, visits, 100*share_over_60 AS over60 FROM vw_wait_by_hour "
                 "WHERE hour_key BETWEEN 7 AND 21 ORDER BY hour_key").df()
fig, ax = plt.subplots(figsize=FIG)
ax.bar(range(len(df)), df.visits, color=[INDIGO if 8 <= h <= 11 else LAV for h in df.hour_key], width=0.72)
ax.set_ylim(0, 6400)
ax.set_yticks([])
spines(ax)
ax2 = ax.twinx()
ax2.plot(range(len(df)), df.over60, color=AMBER, lw=2.3, marker="o", ms=3.5)
i9 = int(np.where(df.hour_key == 9)[0][0])
ax2.annotate("29% wait over 1 hour", (i9, df.over60[i9]), xytext=(i9 + 1.2, 38), fontsize=8.5, color=AMBER,
             fontweight="bold", arrowprops=dict(arrowstyle="-", color=AMBER, lw=1))
ax2.set_ylim(0, 48)
ax2.set_yticks([])
spines(ax2, ())
ax.set_xticks(range(len(df)))
ax.set_xticklabels([f"{h}:00" if h % 3 == 0 else "" for h in df.hour_key], fontsize=8.5)
ax.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=INDIGO), plt.Rectangle((0, 0), 1, 1, color=LAV),
                   plt.Line2D([], [], color=AMBER, lw=2.3, marker="o", ms=3.5)],
          labels=["Arrivals 8:00 to 11:59", "Arrivals other hours", "% over 1 hour"], frameon=False,
          fontsize=7.8, loc="upper right")
save(fig, "01_arrivals.png")

# 2. Where the visit time goes ------------------------------------------------------------
df = con.execute("SELECT * FROM vw_visit_time_by_session").df().set_index("session").loc[ORDER]
fig, ax = plt.subplots(figsize=FIG)
y = np.arange(len(ORDER))[::-1]
ax.barh(y, df.median_wait_min, color=[AMBER if s == "Morning peak" else INDIGO for s in ORDER], height=0.55,
        label="Arrival to end of consultation")
ax.barh(y, df.median_post_min, left=df.median_wait_min, color=LAV, height=0.55, label="After consultation")
for yy, (s, r) in zip(y, df.iterrows()):
    ax.text(r.median_wait_min + r.median_post_min + 0.8, yy,
            f"{r.median_wait_min:.0f} + {r.median_post_min:.0f} min", va="center", fontsize=9)
ax.set_yticks(y)
ax.set_yticklabels(ORDER_LABELS, fontsize=9)
ax.set_xlim(0, 52)
ax.set_xticks([])
spines(ax, ("left",))
ax.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=INDIGO), plt.Rectangle((0, 0), 1, 1, color=LAV)],
          labels=["Arrival to end of consultation", "After consultation"], frameon=False, fontsize=8,
          loc="lower center", bbox_to_anchor=(0.45, 1.0), ncol=2)
save(fig, "02_visit_time.png")

# 3. Morning peak: wait by doctor type ----------------------------------------------------
df = con.execute("""SELECT d.doctor_type, MEDIAN(f.wait_to_consult_min) med,
                    100*AVG(CASE WHEN f.wait_to_consult_min>60 THEN 1.0 ELSE 0 END) o60
                    FROM fact_visit f JOIN dim_hour h ON h.hour_key=f.arrival_hour_key
                    JOIN dim_doctor_type d ON d.doctor_type_key=f.doctor_type_key
                    WHERE h.session='Morning peak' GROUP BY 1 ORDER BY med DESC""").df()
fig, ax = plt.subplots(figsize=FIG)
x = np.arange(len(df))
ax.bar(x, df.med, color=[AMBER if t == "ANCHOR" else LAV for t in df.doctor_type], width=0.55)
for i, r in df.iterrows():
    ax.text(i, r.med + 1, f"{r.med:.0f} min", ha="center", fontsize=11, fontweight="bold")
    ax.text(i, r.med / 2, f"{r.o60:.0f}%\nover 1 hour", ha="center", va="center", fontsize=8.5,
            color="white" if r.doctor_type == "ANCHOR" else INK)
ax.set_xticks(x)
ax.set_xticklabels([DOC[t] for t in df.doctor_type], fontsize=10)
ax.set_ylim(0, 42)
ax.set_yticks([])
spines(ax)
save(fig, "03_doctor_wait.png")

# 4. Doctor mix by session ----------------------------------------------------------------
df = con.execute("SELECT session, doctor_type, 100*share_of_session s FROM vw_doctor_mix_by_session").df()
pv = df.pivot(index="session", columns="doctor_type", values="s").loc[ORDER]
fig, ax = plt.subplots(figsize=FIG)
x = np.arange(len(ORDER))
cover = pv["LOCUM"] + pv["FLOATING"]
ax.bar(x, pv["ANCHOR"], color=INDIGO, width=0.6, label="Permanent")
ax.bar(x, cover, bottom=pv["ANCHOR"], color=AMBER, width=0.6, label="Locum and floating")
for i, s in enumerate(ORDER):
    ax.text(i, pv.loc[s, "ANCHOR"] + cover[s] / 2, f"{cover[s]:.0f}%", ha="center", va="center",
            color="white", fontweight="bold", fontsize=10)
ax.set_xticks(x)
ax.set_xticklabels(ORDER_LABELS, fontsize=9)
ax.set_ylim(0, 128)
ax.set_yticks([])
spines(ax)
ax.legend(frameon=False, fontsize=8, loc="upper center", ncol=2)
save(fig, "04_doctor_mix.png")

# 5. Net revenue per visit by payer, after lab cost ---------------------------------------
df = con.execute("""SELECT payer, net_revenue_per_visit net, lab_cost_per_visit lab, visits
                    FROM vw_revenue_by_payer ORDER BY net""").df()
names = {"PRIVATE": "Self pay", "CORPORATE": "Corporate", "INSURANCE": "Insurance", "HMO": "HMO",
         "MEDICARE": "Medicare"}
fig, ax = plt.subplots(figsize=FIG)
y = np.arange(len(df))
ax.barh(y, df.net, color=[AMBER if p == "PRIVATE" else INDIGO for p in df.payer], height=0.58,
        label="Net revenue after lab cost")
ax.barh(y, df.lab, left=df.net, color=LAV, height=0.58, label="Lab cost")
for yy, r in zip(y, df.itertuples()):
    ax.text(r.net + r.lab + 1.2, yy, f"${r.net:.0f}", va="center", fontsize=9.5, fontweight="bold",
            color=AMBER if r.payer == "PRIVATE" else INK)
ax.set_yticks(y)
ax.set_yticklabels([names[p] for p in df.payer], fontsize=9.5)
ax.set_xlim(0, 100)
ax.set_xticks([])
spines(ax, ("left",))
ax.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=INDIGO), plt.Rectangle((0, 0), 1, 1, color=LAV)],
          labels=["Net revenue after lab cost", "Lab cost"], frameon=False, fontsize=8, loc="lower right")
save(fig, "05_payer_net.png")

# 6. Lab tests by doctor type ---------------------------------------------------------------
df = con.execute("SELECT * FROM vw_lab_by_doctor_type ORDER BY lab_test_rate DESC").df()
fig, ax = plt.subplots(figsize=FIG)
x = np.arange(len(df))
ax.bar(x, 100 * df.lab_test_rate, color=[AMBER if t == "ANCHOR" else LAV for t in df.doctor_type], width=0.55)
for i, r in df.iterrows():
    ax.text(i, 100 * r.lab_test_rate + 0.15, f"{100 * r.lab_test_rate:.1f}%", ha="center", fontsize=11,
            fontweight="bold")
    ax.text(i, 100 * r.lab_test_rate / 2, f"${r.cost_per_test:.0f}\nper test", ha="center", va="center",
            fontsize=8.5, color="white" if r.doctor_type == "ANCHOR" else INK)
ax.set_xticks(x)
ax.set_xticklabels([DOC[t] for t in df.doctor_type], fontsize=10)
ax.set_ylim(0, 7)
ax.set_yticks([])
spines(ax)
ax.set_xlabel("Share of visits with a lab test", fontsize=8.5)
save(fig, "06_lab.png")

# 7. Visits per day by weekday (page 2) ------------------------------------------------------
df = con.execute("""SELECT day_name, SUM(visits)*1.0/COUNT(*) per_day, MIN(isodow(full_date)) dow
                    FROM vw_daily GROUP BY day_name ORDER BY dow""").df()
fig, ax = plt.subplots(figsize=(7.4, 2.45))
ax.bar(df.day_name.str[:3], df.per_day, color=[AMBER if d == "Monday" else (LAV if d in ("Saturday", "Sunday")
                                                else INDIGO) for d in df.day_name], width=0.62)
for i, v in enumerate(df.per_day):
    ax.text(i, v + 60, f"{v:,.0f}", ha="center", fontsize=9.5, fontweight="bold")
ax.set_ylim(0, 4000)
ax.set_yticks([])
spines(ax)
save(fig, "07_weekday.png")
print("charts written to", OUT)
