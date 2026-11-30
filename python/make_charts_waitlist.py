"""
Six charts for Part 1 (national waiting list), drawn from the SQL views.
Output: images/dashboard/wl_*.png, sized for a three-column card layout.
"""
from __future__ import annotations

from pathlib import Path

import duckdb
import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402

# Public Sans (converted from @fontsource/public-sans); falls back to the default font if missing
PUBLIC_SANS = Path(__file__).resolve().parent.parent / "assets" / "fonts"
for _f in PUBLIC_SANS.glob("*.ttf"):
    font_manager.fontManager.addfont(str(_f))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "images" / "dashboard"
OUT.mkdir(parents=True, exist_ok=True)
con = duckdb.connect(str(ROOT / "data" / "hospital.duckdb"), read_only=True)

INDIGO, LAV, AMBER, INK, MID = "#3E2F6B", "#C9C1E3", "#C7801A", "#1A1A1A", "#7B6BAE"
plt.rcParams.update({"font.family": ["Public Sans Thin", "DejaVu Sans"], "font.size": 10, "text.color": INK,
                     "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK})
FIG = (5.4, 2.6)
COVID = pd.Timestamp("2020-03-31")


def spines(ax, keep=("bottom",)):
    for s in ("top", "right", "left", "bottom"):
        ax.spines[s].set_visible(s in keep)


def covid_band(ax, top):
    ax.axvspan(COVID, pd.Timestamp("2021-03-31"), color="#F4F1FA", zorder=0)
    ax.text(pd.Timestamp("2020-04-15"), top, "COVID period", fontsize=8, color=INDIGO, va="top")


def date_axis(ax):
    ax.xaxis.set_major_locator(mdates.YearLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax.set_xlim(pd.Timestamp("2017-12-15"), pd.Timestamp("2021-05-20"))


def save(fig, name):
    fig.tight_layout()
    fig.savefig(OUT / name, dpi=180, facecolor="white")
    plt.close(fig)


# 1. Size of the list ---------------------------------------------------------------------
df = con.execute("SELECT month_end, patients FROM vw_wl_monthly_total ORDER BY month_end").df()
df.month_end = pd.to_datetime(df.month_end)
fig, ax = plt.subplots(figsize=FIG)
covid_band(ax, 735000)
ax.plot(df.month_end, df.patients, color=INDIGO, lw=2.6)
for d, lbl in ((pd.Timestamp("2018-03-31"), "584,169"), (COVID, "640,441"), (pd.Timestamp("2021-03-31"), "708,729")):
    v = df.loc[df.month_end == d, "patients"].iloc[0]
    ax.scatter([d], [v], color=AMBER if d.year == 2021 else INDIGO, zorder=3, s=28)
    ax.text(d, v + 9000, lbl, ha="center", fontsize=9, fontweight="bold", color=AMBER if d.year == 2021 else INK)
ax.set_ylim(540000, 740000)
ax.set_yticks([])
date_axis(ax)
spines(ax)
save(fig, "wl_01_list_size.png")

# 2. Share waiting over 12 months, by case type ---------------------------------------------
df = con.execute("SELECT month_end, case_type, 100*share_over_12 s FROM vw_wl_monthly_by_case_type").df()
df.month_end = pd.to_datetime(df.month_end)
pv = df.pivot(index="month_end", columns="case_type", values="s").sort_index()
fig, ax = plt.subplots(figsize=FIG)
covid_band(ax, 52)
for ct, col in (("Outpatient", INDIGO), ("Inpatient", AMBER), ("Day Case", MID)):
    ax.plot(pv.index, pv[ct], color=col, lw=2.4)
    ax.text(pv.index[-1] + pd.Timedelta(days=12), pv[ct].iloc[-1], f"{ct} {pv[ct].iloc[-1]:.0f}%",
            va="center", fontsize=8.5, color=col, fontweight="bold")
ax.set_ylim(0, 52)
ax.set_yticks([])
date_axis(ax)
ax.set_xlim(pd.Timestamp("2017-12-15"), pd.Timestamp("2021-12-20"))
spines(ax)
save(fig, "wl_02_share_over_12.png")

# 3. Day case and inpatient numbers ----------------------------------------------------------
fig, ax = plt.subplots(figsize=FIG)
covid_band(ax, 9000)
dfn = con.execute("SELECT month_end, case_type, patients FROM vw_wl_monthly_by_case_type "
                  "WHERE case_type IN ('Day Case','Inpatient')").df()
dfn.month_end = pd.to_datetime(dfn.month_end)
pn = dfn.pivot(index="month_end", columns="case_type", values="patients").sort_index()
for ct, col in (("Day Case", MID), ("Inpatient", AMBER)):
    ax.plot(pn.index, pn[ct], color=col, lw=2.4)
    ax.text(pn.index[-1] + pd.Timedelta(days=12), pn[ct].iloc[-1], f"{ct}\n{pn[ct].iloc[-1]:,.0f}",
            va="center", fontsize=8.5, color=col, fontweight="bold")
peak = pn["Day Case"].idxmax()
ax.text(peak, pn["Day Case"].max() + 1500, f"{pn['Day Case'].max():,.0f}", ha="center", fontsize=8.5)
ax.set_ylim(0, 72000)
ax.set_yticks([])
date_axis(ax)
ax.set_xlim(pd.Timestamp("2017-12-15"), pd.Timestamp("2021-12-31"))
spines(ax)
save(fig, "wl_03_daycase_inpatient.png")

# 4. Age profile growth (index: Jan 2018 = 100) ------------------------------------------------
df = con.execute("SELECT month_end, age_profile, patients FROM vw_wl_monthly_by_age "
                 "WHERE age_profile <> 'Not recorded'").df()
df.month_end = pd.to_datetime(df.month_end)
pv = df.pivot(index="month_end", columns="age_profile", values="patients").sort_index()
idx = 100 * pv / pv.iloc[0]
fig, ax = plt.subplots(figsize=FIG)
covid_band(ax, 136)
for ag, col in (("65+", AMBER), ("16-64", INDIGO), ("0-15", MID)):
    ax.plot(idx.index, idx[ag], color=col, lw=2.4)
    ch = idx[ag].iloc[-1] - 100
    ax.text(idx.index[-1] + pd.Timedelta(days=12), idx[ag].iloc[-1], f"{ag}  {ch:+.0f}%",
            va="center", fontsize=8.5, color=col, fontweight="bold")
ax.axhline(100, color="#BBBBBB", lw=0.8, ls="--")
ax.set_ylim(90, 138)
ax.set_yticks([])
date_axis(ax)
ax.set_xlim(pd.Timestamp("2017-12-15"), pd.Timestamp("2021-12-31"))
spines(ax)
save(fig, "wl_04_age_trend.png")

# 5. Top 5 specialties, latest month -----------------------------------------------------------
df = con.execute("SELECT * FROM vw_wl_specialty_latest WHERE size_rank <= 5 ORDER BY size_rank DESC").df()
fig, ax = plt.subplots(figsize=FIG)
y = np.arange(len(df))
over = df.over_12_months
ax.barh(y, df.patients - over, color=LAV, height=0.6, label="Under 12 months")
ax.barh(y, over, left=df.patients - over, color=[AMBER if s >= 0.6 else INDIGO for s in df.share_over_12],
        height=0.6, label="12 months or more")
for yy, r in zip(y, df.itertuples()):
    ax.text(r.patients + 1500, yy, f"{r.patients:,.0f}, {100 * r.share_over_12:.0f}% a year or more",
            va="center", fontsize=8.5, color=AMBER if r.share_over_12 >= 0.6 else INK,
            fontweight="bold" if r.share_over_12 >= 0.6 else "normal")
ax.set_yticks(y)
ax.set_yticklabels([s.replace("Otolaryngology (ENT)", "ENT") for s in df.specialty_name], fontsize=9.5)
ax.set_xlim(0, 150000)
ax.set_xticks([])
spines(ax, ("left",))
ax.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=LAV), plt.Rectangle((0, 0), 1, 1, color=INDIGO)],
          labels=["Under 12 months", "12 months or more"], frameon=False, fontsize=8, ncol=2,
          loc="lower center", bbox_to_anchor=(0.45, 0.98))
save(fig, "wl_05_top_specialties.png")

# 6. Time bands by age profile, latest month (100% stacked) -------------------------------------
df = con.execute("SELECT * FROM vw_wl_time_band_by_age_latest WHERE age_profile <> 'Not recorded' "
                 "AND time_band <> 'Not recorded'").df()
pv = df.pivot_table(index="age_profile", columns="band_sort", values="share_of_age", aggfunc="sum").loc[["65+", "16-64", "0-15"]]
cols = ["#E6E1F2", "#C9C1E3", "#A497CC", "#7B6BAE", "#E8B66A", "#D39236", "#B0680C"]
names = ["0-3", "3-6", "6-9", "9-12", "12-15", "15-18", "18+"]
fig, ax = plt.subplots(figsize=FIG)
left = np.zeros(len(pv))
for i, b in enumerate(sorted(pv.columns)):
    ax.barh(range(len(pv)), 100 * pv[b], left=left, color=cols[i], height=0.6, label=names[i])
    left += 100 * pv[b].to_numpy()
over12 = 100 * pv[[5, 6, 7]].sum(axis=1)
for i, v in enumerate(over12):
    ax.text(101, i, f"{v:.0f}% a year\nor more", va="center", fontsize=8.5, color=AMBER, fontweight="bold")
ax.set_yticks(range(len(pv)))
ax.set_yticklabels(["65+", "16-64", "0-15"], fontsize=10)
ax.set_xlim(0, 118)
ax.set_xticks([])
spines(ax, ("left",))
ax.legend(title="Months waiting", title_fontsize=8, fontsize=7.5, frameon=False, ncol=7,
          loc="lower center", bbox_to_anchor=(0.45, 1.0), handlelength=1.2, columnspacing=0.8)
save(fig, "wl_06_bands_by_age.png")
print("waiting list charts written")
