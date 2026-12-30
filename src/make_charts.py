"""
Draw the README charts from the analytics views.

Usage: python -m src.make_charts
"""
import matplotlib
matplotlib.use("Agg")             # write PNG files, no window needed
import matplotlib.dates as mdates
import matplotlib.pyplot as plt

from src.load import PROJECT_DIR, warehouse

OUT = PROJECT_DIR / "docs"
BLUE, LIGHT_BLUE = "#257de0", "#9dc8f7"
INK, GREY, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
SOURCE = "Source: Grid-India daily PSP reports"

plt.rcParams.update({
    "font.size": 11, "text.color": INK, "axes.edgecolor": AXIS,
    "xtick.color": GREY, "ytick.color": GREY, "axes.labelcolor": GREY,
    "axes.spines.top": False, "axes.spines.right": False,
})


def fetch(sql):
    with warehouse() as cur:
        cur.execute(sql)
        return cur.fetchall()


def save(fig, ax, title, subtitle, name):
    ax.set_title(title, loc="left", fontsize=14, fontweight="bold", pad=28)
    ax.text(0, 1.03, subtitle, transform=ax.transAxes, color=GREY)
    fig.text(0.01, 0.01, SOURCE, color=GREY, fontsize=9)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(OUT / name, dpi=150, facecolor="white")
    plt.close(fig)
    print("saved", OUT / name)


def mp_daily():
    rows = fetch("SELECT full_date, max_demand_met_mw, demand_7d_avg_mw "
                 "FROM v_mp_daily ORDER BY full_date")
    days = [r[0] for r in rows]
    demand = [float(r[1]) for r in rows]
    average = [float(r[2]) for r in rows]

    fig, ax = plt.subplots(figsize=(10, 5))
    ax.plot(days, demand, color=LIGHT_BLUE, linewidth=1.2, label="Daily maximum")
    # the first 6 days do not have a full 7-day window yet
    ax.plot(days[6:], average[6:], color=BLUE, linewidth=2.2, label="7-day average")

    top = max(range(len(demand)), key=demand.__getitem__)
    ax.plot(days[top], demand[top], "o", color=BLUE, markersize=8,
            markeredgecolor="white", markeredgewidth=1.5)
    ax.annotate(f"{demand[top]:,.0f} MW on {days[top]:%d %b}",
                (days[top], demand[top]), xytext=(-12, 4),
                textcoords="offset points", ha="right", fontweight="bold")

    ax.set_ylim(0, max(demand) * 1.12)
    ax.yaxis.set_major_formatter(lambda v, _: f"{v / 1000:.0f}K" if v else "0")
    ax.xaxis.set_major_locator(mdates.MonthLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.legend(frameon=False, loc="lower right", ncols=2)
    save(fig, ax, "Madhya Pradesh: maximum demand met each day",
         f"MW, {days[0]:%d %b %Y} to {days[-1]:%d %b %Y}", "mp_daily_demand.png")


def bars(labels, values, fmt, title, subtitle, name):
    fig, ax = plt.subplots(figsize=(10, 0.55 * len(labels) + 1.9))
    drawn = ax.barh(labels, values, color=BLUE, height=0.55)
    ax.bar_label(drawn, labels=[fmt.format(v) for v in values], padding=5, color=INK)
    ax.invert_yaxis()             # first row on top
    ax.set_xlim(0, max(values) * 1.12)
    ax.xaxis.set_visible(False)   # every bar already has its value
    ax.spines["bottom"].set_visible(False)
    ax.tick_params(axis="y", length=0, labelcolor=INK)
    save(fig, ax, title, subtitle, name)


def mp_season():
    rows = fetch("SELECT season, days, avg_demand_mw FROM v_season_demand "
                 "WHERE state_name = 'Madhya Pradesh' ORDER BY avg_demand_mw DESC")
    bars([f"{season} ({days} days)" for season, days, _ in rows],
         [float(r[2]) for r in rows], "{:,.0f}",
         "Madhya Pradesh: average daily maximum demand by season",
         "MW, days of data in brackets", "mp_season_demand.png")


def shortage():
    rows = fetch("SELECT state_name, shortage_mu FROM v_shortage_30d "
                 "WHERE shortage_mu > 0 ORDER BY shortage_mu DESC LIMIT 8")
    last = fetch("SELECT max(full_date) FROM v_mp_daily")[0][0]
    bars([r[0] for r in rows], [float(r[1]) for r in rows], "{:,.1f}",
         "States with the most energy shortage",
         f"Million units (MU), total of the 30 days up to {last:%d %b %Y}",
         "shortage_30d.png")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    mp_daily()
    mp_season()
    shortage()