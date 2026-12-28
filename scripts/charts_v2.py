"""The seven charts for posts/gwinnett-county-rents, redrawn in the new site design.

Follows ~/.claude/d4tp-process/CHARTS.md, "Rebuilding an older chart": only the look
changes. Every number is computed by the same functions and saved files as
scripts/09_charts.py, which drew the published charts. Each chart writes a PNG, a CSV
(date, value, series) and a .meta.json to posts/gwinnett-county-rents/images/v2/.

    .venv/bin/python scripts/charts_v2.py [01 02 ...]     (07 takes over a minute)
"""
import csv
import io
import math
import os
import sys
import zipfile
from importlib import import_module
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, os.path.expanduser("~/.claude/d4tp-process"))
import matplotlib as mpl  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402

old = import_module("09_charts")
import d4tp_chart_style as d4  # noqa: E402

OUT = old.ROOT / "posts" / old.SLUG / "images" / "v2"
METHOD = "https://github.com/Data4ThePeople/GwinnettCounty/blob/main/DATASETS.md"
TOOL = "Data 4 The People, Rentals Within Reach, from Census Bureau American Community Survey 5-year estimates"
PUMS = "Census Bureau, American Community Survey 5-year microdata"
PERIOD = {"2009": "2005-2009", "2014": "2010-2014", "2019": "2015-2019", "2024": "2020-2024"}
G, FK, pct = old.G, old.FK, old.pct
BLUE, GRAY = d4.SERIES[0], d4.CONTEXT
BOLD = {"fontweight": "semibold"}
WHITE = {"facecolor": d4.BG, "edgecolor": "none", "pad": 1}     # behind a label, so no gridline runs through it
mpl.rcdefaults()
mpl.use("Agg")
d4.use()


def out(fig, stem, rows, *, source=TOOL, **meta):
    d4.save(fig, OUT / (stem + ".png"))
    plt.close(fig)
    with open(OUT / (stem + ".csv"), "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["date", "value", "series"])
        w.writerows(rows)
    d4.write_meta(OUT / stem, source=source, data_through="2024-12-31", method_link=METHOD, **meta)


def signed(v, nd=0):
    s = "%.*f" % (nd, abs(v))
    return ("+" if v > 0 else "\u2212" if float(s) else "") + s + "%"


def bare(ax):
    ax.grid(False)
    ax.set_xticks([])
    ax.spines["bottom"].set_visible(False)
    ax.tick_params(axis="y", labelcolor=d4.TEXT)


# ---------------------------------------------------------------- 01 map
# label placement only, in map degrees
NUDGE_MAP = {"Fulton": (0.138, 0.275), "Rockdale": (0.016, -0.012), "Clayton": (-0.005, 0.02), "Dawson": (0.02, -0.06),
             "Paulding": (0.015, -0.03), "Fayette": (-0.008, 0.0), "Meriwether": (-0.012, 0.0), "Spalding": (0.012, 0.0)}


def atlanta_map():
    import numpy as np
    import pandas as pd
    import shapefile
    from matplotlib.colors import LinearSegmentedColormap
    from matplotlib.patches import Polygon

    _, S, weak, _, _ = old.C1.build()
    l1 = pd.read_excel(old.ROOT / "data" / "raw" / "omb" / "list1_2023.xlsx", header=2, dtype=str)
    metro = l1[l1["CBSA Code"] == "12060"]
    fips = set(metro["FIPS State Code"] + metro["FIPS County Code"])
    base = "cb_2024_us_county_500k"
    z = zipfile.ZipFile(old.AH / "data" / "raw" / "cb" / (base + ".zip"))
    sf = shapefile.Reader(shp=io.BytesIO(z.read(base + ".shp")), dbf=io.BytesIO(z.read(base + ".dbf")))
    names = [f[0] for f in sf.fields[1:]]
    kx = math.cos(math.radians(33.8))
    shapes = {}
    for rec, shp in zip(sf.records(), sf.shapes()):
        r = dict(zip(names, rec))
        if r["GEOID"] in fips:
            parts = list(shp.parts) + [len(shp.points)]
            shapes[r["GEOID"]] = (r["NAME"], [[(x * kx, y) for x, y in shp.points[a:b]] for a, b in zip(parts, parts[1:])])
    assert len(shapes) == 29
    vals = {f: S[f]["2024"] for f in fips}
    # one hue, D4TP blue: the smaller the share within reach, the darker. The scale stops at 40%, as before.
    top = 40
    cmap = LinearSegmentedColormap.from_list("reach", [d4.ACCENT_PRESS, d4.ACCENT, d4.ACCENT_SUBTLE])
    fig = plt.figure(figsize=(8, 8.7), dpi=d4.DPI)
    ax = fig.add_axes([0.01, 0.015, 0.98, 0.97])
    ax.set_axis_off()
    for f, (nm, rings) in shapes.items():
        for ring in rings:
            ax.add_patch(Polygon(ring, closed=True, facecolor=cmap(min(vals[f] - 10, top - 10) / (top - 10)),
                                 edgecolor=d4.BG, lw=1.4))
            if weak[f][3]:
                ax.add_patch(Polygon(ring, closed=True, fill=False, edgecolor=GRAY, lw=0, hatch="//"))
    for ring in shapes[G][1]:
        ax.add_patch(Polygon(ring, closed=True, fill=False, edgecolor=d4.SERIES[1], lw=4, zorder=5))
    for f, (nm, rings) in shapes.items():
        ring = max(rings, key=len)
        nxt = ring[1:] + ring[:1]
        cr = [x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(ring, nxt)]
        cx = sum((a[0] + b[0]) * c for a, b, c in zip(ring, nxt, cr)) / (3 * sum(cr))
        cy = sum((a[1] + b[1]) * c for a, b, c in zip(ring, nxt, cr)) / (3 * sum(cr))
        dx, dy = NUDGE_MAP.get(nm, (0, 0))
        dark = vals[f] < 28
        small = nm in ("Rockdale", "Clayton", "Fulton")
        ax.text(cx + dx, cy + dy, "%s\n%.1f%%" % (nm, vals[f]), ha="center", va="center", linespacing=1.1,
                color=d4.ON_ACCENT if dark else d4.TEXT, fontsize=15.5 if f == G else 9.5 if nm == "Rockdale" else 11 if small else 12.5,
                fontweight="bold" if f == G else "semibold", zorder=6,
                bbox={"facecolor": cmap(min(vals[f] - 10, 30) / 30), "edgecolor": "none", "pad": 1} if weak[f][3] else None)
    ax.plot(-84.3915 * kx, 33.7537, marker="*", ms=17, color=d4.SERIES[1], markeredgecolor=d4.BG, zorder=7)
    ax.text(-84.3915 * kx + 0.014, 33.7537 - 0.035, "Downtown\nAtlanta", color=d4.ON_ACCENT, fontsize=10, ha="right",
            va="top", zorder=7, linespacing=1.1)
    ax.autoscale_view()
    ax.set_aspect("equal")
    cax = fig.add_axes([0.58, 0.075, 0.38, 0.02])
    cax.imshow(np.linspace(0, 1, 200)[None, :], cmap=cmap, aspect="auto", extent=[10, top, 0, 1])
    cax.grid(False)
    cax.set_yticks([])
    cax.set_xticks([10, 20, 30, 40], ["10%", "20%", "30%", "40%+"], fontsize=13)
    cax.spines["bottom"].set_visible(False)
    cax.set_title("Share within reach", fontsize=d4.NOTE_PT, color=d4.TEXT, loc="left", pad=8, **BOLD)
    order = sorted(shapes, key=lambda f: vals[f])
    out(fig, "01-atlanta-map", [("2020-2024", round(vals[f], 1), shapes[f][0] + " County, GA") for f in order],
        title="Rentals within reach in metro Atlanta, by county", width="wide",
        caption="Share of rentals within reach of the median renter household, 2020-2024, for the 29 counties of the Atlanta "
                "metro area. Darker blue means a smaller share. Striped counties have low-reliability estimates.",
        source=TOOL + ", 2020-2024. County lines: Census Bureau, 2024",
        alt="Map of the 29 counties of the Atlanta metro area, shaded blue by the share of rentals within reach in 2020-2024, "
            "darker for smaller shares. Gwinnett County, northeast of downtown Atlanta and outlined in orange, is lowest at "
            "10.5%. Clayton is 11.0%, DeKalb 14.0%, Henry 18.2%, Cobb 23.9% and Fulton 24.6%. Outer counties run higher, up to "
            "70.0% in Haralson County.")


# ---------------------------------------------------------------- 02 ten lowest counties
def ranking():
    H, _, _, ranked, _ = old.C1.build()
    top = [(v, u) for v, u in ranked if H["units"][u]["college"] < old.C1.COLLEGE_SHARE][:10]
    assert top[0][1] == G
    names = [H["units"][u]["name"].replace(" County", "") for _, u in top]
    fig, ax = d4.figure(1600, 1200)
    ax.barh(names, [v for v, _ in top], height=0.62, color=[BLUE if u == G else GRAY for _, u in top])
    for i, (v, u) in enumerate(top):
        ax.annotate("%.1f%%" % v, (v, i), xytext=(6, 0), textcoords="offset points", va="center", fontsize=d4.TICK_PT,
                    color=BLUE if u == G else d4.TEXT, **BOLD)
    ax.invert_yaxis()
    ax.set_xlim(0, max(v for v, _ in top) * 1.15)
    bare(ax)
    out(fig, "02-least-affordable", [("2020-2024", round(v, 1), n) for (v, _), n in zip(top, names)],
        title="The 10 counties with the lowest share within reach",
        caption="Share of rentals within reach of the median renter household, 2020-2024. Counties with at least 1,000 "
                "rentals, leaving out college counties and low-reliability estimates.",
        source=TOOL + ", 2020-2024",
        alt="Bar chart of the 10 counties with the lowest share of rentals within reach in 2020-2024, leaving out college "
            "counties. Gwinnett County, Georgia, in blue, is lowest at 10.5%, followed by Clayton County, Georgia, at 11.0%, "
            "Lincoln County, New Mexico, at 11.8% and DeKalb County, Georgia, at 14.0%. The rest, in gray, range from 14.2% "
            "to 15.4%.")


# ---------------------------------------------------------------- 03 stacked bars
def stacked():
    f = old.H_["units"][G]["f"]
    n = {k: sum(f[k]["r"]) for k in FK}
    sh = {k: old.tool_share(f[k], k) for k in FK}
    w = {k: n[k] * sh[k] / 100 for k in FK}
    fig, ax = d4.figure(1600, 1250)
    xs = list(range(len(FK)))
    ax.bar(xs, [w[k] for k in FK], color=BLUE, width=0.66)
    ax.bar(xs, [n[k] - w[k] for k in FK], bottom=[w[k] for k in FK], color=GRAY, width=0.66)
    for x, k in zip(xs, FK):
        ax.text(x, w[k] / 2, "%s\n%.1f%%" % (format(round(w[k], -2), ",.0f"), sh[k]), ha="center", va="center",
                color=d4.ON_ACCENT, fontsize=13, linespacing=1.12, **BOLD)
        ax.text(x, n[k] + 1200, format(round(n[k], -2), ",.0f"), ha="center", va="bottom", fontsize=d4.TICK_PT,
                bbox=WHITE, **BOLD)
    ax.set_xticks(xs, [PERIOD[k] for k in FK])
    ax.set_ylim(0, max(n.values()) * 1.12)
    ax.yaxis.set_major_formatter(mpl.ticker.FuncFormatter(lambda v, _: format(v, ",.0f")))
    ax.text(0, 1.05, "Within reach", transform=ax.transAxes, color=d4.SERIES_TEXT[0], fontsize=d4.LABEL_PT, **BOLD)
    ax.text(0.27, 1.05, "Out of reach", transform=ax.transAxes, color=d4.TEXT_MUTED, fontsize=d4.LABEL_PT, **BOLD)
    rows = [(PERIOD[k], v, s) for k in FK for v, s in ((round(n[k]), "All rentals"), (round(w[k]), "Rentals within reach"),
                                                      (round(sh[k], 1), "Share within reach, percent"))]
    out(fig, "03-rentals-within-reach", rows, cadence="5-year periods",
        title="Gwinnett\u2019s rentals grew, but fewer were within reach",
        caption="Rentals with a cash rent in Gwinnett County, rounded to the nearest 100. Totals are on top of the bars.",
        alt="Stacked bar chart of Gwinnett County rentals in four periods, with rentals within reach in blue and the rest in "
            "gray. All rentals grew from 65,800 in 2005-2009 to 85,500, 97,300 and 107,200 in 2020-2024. Rentals within reach "
            "were 16,800 (25.5%), then 15,500 (18.1%), then 20,900 (21.5%), then 11,300 (10.5%).")


# ---------------------------------------------------------------- 04 scatter
# label offsets in points, placement only
NUDGE = {"Newton": (-8, -10), "Coweta": (8, 7), "Fulton": (0, 14), "Clayton": (0, -14), "Carroll": (0, 14), "Paulding": (0, 14), "Forsyth": (-9, 0), "Cobb": (9, -9), "DeKalb": (9, -7)}


def income_vs_rent():
    big = [o for o in old.G8.metro_changes() if o[4] >= 10000]
    fig, ax = d4.figure(1600, 1350)
    lo, hi = -10, 45
    ax.plot([lo, hi], [lo, hi], color=d4.TEXT_MUTED, lw=1.4, ls=(0, (4, 4)))
    ax.text(45, 32.5, "Rent and income\nrose at the\nsame rate", color=d4.TEXT_MUTED, fontsize=13, ha="right", va="top",
            linespacing=1.15, bbox=WHITE)
    for ch, m, r1, mr, n, name, f in big:
        me = f == G
        ax.scatter(ch, mr, s=150 if me else 80, color=BLUE if me else GRAY, zorder=3, linewidths=0)
        if me:
            ax.annotate("%s\nincome %s,\nrent %s" % (name, signed(ch), signed(mr)), (ch, mr), xytext=(0, 11),
                        textcoords="offset points", ha="center", va="bottom", color=BLUE, fontsize=d4.TICK_PT,
                        linespacing=1.15, **BOLD)
        else:
            dx, dy = NUDGE.get(name, (9, 3))
            ax.annotate(name, (ch, mr), xytext=(dx, dy), textcoords="offset points", ha="center" if not dx else "right" if dx < 0 else "left",
                        va="center", fontsize=13)
    ax.axhline(0, color=GRAY, lw=1)
    ax.axvline(0, color=GRAY, lw=1)
    ax.set_xlim(lo, hi)
    ax.set_ylim(0, hi)
    ax.set_yticks(range(10, hi + 1, 10))
    fmt = mpl.ticker.FuncFormatter(lambda v, _: signed(v))
    ax.xaxis.set_major_formatter(fmt)
    ax.yaxis.set_major_formatter(fmt)
    ax.set_xlabel("Change in median renter household income")
    ax.set_ylabel("Change in median gross rent")
    ax.spines["bottom"].set_visible(False)
    rows = [("2005-2009 to 2020-2024", round(v, 1), "%s: %s" % (o[5], s)) for o in big
            for v, s in ((o[0], "change in median renter income, percent"), (o[3], "change in median rent, percent"))]
    out(fig, "04-income-vs-rent", rows, title="Rent outran renter income in Gwinnett",
        caption="Change from 2005-2009 to 2020-2024 after inflation, in the 15 Atlanta-area counties with at least 10,000 "
                "renter households. Above the dashed line, rent rose faster than renter income. Gwinnett\u2019s income change has "
                "a margin of about 5 points either way.",
        source="Census Bureau, American Community Survey 5-year estimates; BLS consumer price index",
        alt="Scatter plot of 15 Atlanta-area counties, with the change in median renter income across and the change in median "
            "rent up, 2005-2009 to 2020-2024, after inflation. Gwinnett, in blue at income up 8% and rent up 32%, sits farthest "
            "above the dashed line where the two rose at the same rate. Clayton, DeKalb and Cherokee, in gray, are close behind "
            "it.")


# ---------------------------------------------------------------- 05 rents of the types that grew most
def new_to_market_rents():
    line = old.ceiling("2024")
    data = []
    for name, t, e in old.NEW_TO_MARKET:
        rows = old.group_rows("2024", t, e)
        data.append((name.replace(" built ", "\nbuilt "), old.N7.wmedian(rows), old.N7.within(rows, line)))
    fig, ax = d4.figure(1600, 1000)
    y = [2, 1, 0]
    ax.barh(y, [v for _, v, _ in data], color=GRAY, height=0.55)
    ax.set_yticks(y, [n for n, _, _ in data])
    for yy, (_, v, sh) in zip(y, data):
        ax.annotate("$%s" % format(round(v, -1), ",.0f"), (v, yy), xytext=(7, 1), textcoords="offset points", va="bottom",
                    fontsize=d4.TICK_PT, **BOLD)
        ax.annotate("%.0f%% within reach" % sh, (v, yy), xytext=(7, -1), textcoords="offset points", va="top", fontsize=13)
    ax.axvline(line, color=BLUE, lw=3)
    ax.annotate("Affordable to the median\nrenter household: $%s" % format(round(line, -1), ",.0f"), (line, 2.42),
                xytext=(8, 0), textcoords="offset points", color=BLUE, fontsize=d4.NOTE_PT, va="bottom", linespacing=1.15, **BOLD)
    ax.set_xlim(0, max(v for _, v, _ in data) * 1.45)
    ax.set_ylim(-0.4, 2.95)
    bare(ax)
    rows = [("2020-2024", v, n.replace("\n", " ") + s) for n, r, sh in data
            for v, s in ((round(r, -1), ": median monthly rent, dollars"), (round(sh), ": percent within reach"))]
    out(fig, "05-new-to-market-rents", rows + [("2020-2024", round(line, -1), "Affordable to the median renter household, dollars")],
        title="The rental types that grew most were mostly out of reach",
        caption="Median monthly rent in Gwinnett County, 2020-2024, for the three types that added the most rentals since "
                "2005-2009, rounded to the nearest $10. Rents include utilities. Apartments are buildings with 5 or more units.",
        source=PUMS,
        alt="Bar chart of median monthly rent in Gwinnett County in 2020-2024. A blue line marks the $1,250 the median renter "
            "household could afford, and all three gray bars run past it. Houses built before 2000 $1,990, with 10% within "
            "reach. Apartments built 2010 or later $1,870, with 8% within reach. Houses built 2010 or later $2,500, with 2% "
            "within reach.")


# ---------------------------------------------------------------- 06 slope chart
def older_apartment_rents():
    k = old.CPI["2024"] / old.CPI["2009"]
    rent = {v: old.N7.wmedian(old.group_rows(v, "5+ unit apartments", "before 2000")) for v in ("2009", "2024")}
    line = {v: old.ceiling(v) for v in ("2009", "2024")}
    r = [round(rent["2009"] * k, -1), round(rent["2024"], -1)]
    a = [round(line["2009"] * k, -1), round(line["2024"], -1)]
    up = [pct(d["2009"] * k, d["2024"]) for d in (rent, line)]
    fig, ax = d4.figure(1600, 1100)
    xs = [0, 1]
    ax.fill_between(xs, a, r, color=d4.SERIES[1], alpha=0.13, lw=0)
    for slot, vals, name, ch in ((1, r, "Median rent,\nolder apartments", up[0]),
                                 (0, a, "Affordable to\nthe median\nrenter household", up[1])):
        ax.plot(xs, vals, color=d4.SERIES[slot], lw=3.4, marker="o", ms=10, zorder=3)
        ax.text(-0.04, vals[0], "$%s" % format(vals[0], ",.0f"), ha="right", va="center", fontsize=d4.TICK_PT, **BOLD)
        ax.text(1.04, vals[1], "$%s" % format(vals[1], ",.0f"), ha="left", va="center", fontsize=d4.TICK_PT, **BOLD)
        ax.text(1.27, vals[1], "%s\nup %.0f%% after\ninflation" % (name, ch), ha="left", va="center", fontsize=d4.NOTE_PT,
                color=d4.SERIES_TEXT[slot], linespacing=1.2, **BOLD)
    for x, y, rv, av, ha in ((0.05, (r[0] + a[0]) / 2 + 13, r[0], a[0], "left"), (0.95, (r[1] + a[1]) / 2, r[1], a[1], "right")):
        gap = "Gap $%s" if x < 0.5 else "Gap\n$%s"
        ax.text(x, y, gap % format(rv - av, ",.0f"), ha=ha, va="center", color=d4.TEXT_MUTED, fontsize=13, linespacing=1.2)
    ax.set_xticks(xs, [PERIOD["2009"], PERIOD["2024"]])
    ax.set_xlim(-0.25, 1.05)
    ax.set_ylim(min(a) - 250, max(r) + 150)
    ax.set_yticks([])
    ax.grid(False)
    ax.spines["bottom"].set_visible(False)
    rows = [(PERIOD[p], v, s) for s, vals in (("Median rent, apartments built before 2000", r),
                                              ("Affordable to the median renter household", a))
            for p, v in zip(("2009", "2024"), vals)]
    out(fig, "06-older-apartment-rents", rows, title="Older apartment rents outran what renters could afford",
        caption="Gwinnett County, dollars a month in 2024 dollars, rounded to the nearest $10. Older apartments are in "
                "buildings with 5 or more units built before 2000. Affordable means 30% of after-tax income.",
        source=PUMS + "; Data 4 The People, Rentals Within Reach",
        alt="Slope chart of Gwinnett County amounts in 2024 dollars for apartments built before 2000. The median rent, in "
            "orange, rose from $1,260 in 2005-2009 to $1,660 in 2020-2024, up 31% after inflation. The amount the median renter "
            "household could afford, in blue, rose from $1,160 to $1,250, up 8%. The gap between them grew from $100 to $410.")


# ---------------------------------------------------------------- 07 full-time renter pay
def national_pay():
    res, rent, hot, metro, names, counts = old.N15.compute()
    pool = sorted((f for f in res if f in hot), key=lambda f: res[f][0], reverse=True)
    labels = [names[f].replace(" County", "").split(",")[0] + ", " + old.STATE_AB[f[:2]] for f in pool]
    vals = [res[f][0] for f in pool]
    moe = [1.645 * res[f][1] for f in pool]
    slot = [0 if f == G else 1 if metro[f].startswith("Atlanta") else None for f in pool]
    fig, ax = d4.figure(1600, 2700)
    y = list(range(len(pool)))[::-1]
    ax.barh(y, vals, color=[GRAY if s is None else d4.SERIES[s] for s in slot], height=0.66)
    ax.errorbar(vals, y, xerr=moe, fmt="none", ecolor=d4.TEXT, elinewidth=1.3, capsize=3.5, capthick=1.3)
    for yy, v, m, s in zip(y, vals, moe, slot):
        ax.text(v + m + 0.8 if v >= 0 else v - m - 0.8, yy, signed(v, 1), va="center", ha="left" if v >= 0 else "right",
                fontsize=13, color=d4.TEXT if s is None else d4.SERIES_TEXT[s], **BOLD)
    ax.set_yticks(y, labels, fontsize=13)
    ax.axvline(0, color=GRAY, lw=1)
    ax.set_xlim(min(v - m for v, m in zip(vals, moe)) - 11, max(v + m for v, m in zip(vals, moe)) + 9)
    ax.set_ylim(-0.8, len(pool) + 0.8)
    bare(ax)
    # the words fill the empty lower right of the plot
    for yy, words, col in ((8.6, "Gwinnett", d4.SERIES_TEXT[0]), (7.4, "Other Atlanta-area\ncounties", d4.SERIES_TEXT[1]),
                           (5.0, "All other counties", d4.TEXT_MUTED)):
        ax.text(27, yy, words, color=col, fontsize=d4.TICK_PT, va="top", linespacing=1.15, **BOLD)
    span = "2005-2009 to 2020-2024"
    rows = [(span, round(x, 1), n + s) for n, v, m in zip(labels, vals, moe)
            for x, s in ((v, ": change in pay, percent"), (m, ": 90% margin, points"))]
    out(fig, "07-renter-pay", rows, title="Full-time renter pay where rent rose 25% or more", width="wide",
        caption="Change in median earnings of renters who worked full time all year, 2005-2009 to 2020-2024, after inflation, "
                "in 37 counties in large metro areas. Lines show 90% margins, so the order near the bottom is not certain.",
        source=PUMS + "; BLS consumer price index",
        alt="Bar chart of the change in full-time renter pay, 2005-2009 to 2020-2024, after inflation, in 37 large-metro "
            "counties where rent rose 25% or more. San Francisco is highest at 44.5%. The middle county rose about 15%. "
            "Atlanta-area counties are in orange: Cobb rose 6.7%, DeKalb 9.9% and Fulton 21.2%. Only Gwinnett, in blue, down "
            "3.3%, and Cherokee, down 6.0%, show a drop. Lines on each bar show the margin of error, widest for Cherokee.")


CHARTS = {"01": atlanta_map, "02": ranking, "03": stacked, "04": income_vs_rent, "05": new_to_market_rents,
          "06": older_apartment_rents, "07": national_pay}

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for key in sys.argv[1:] or CHARTS:
        CHARTS[key]()
