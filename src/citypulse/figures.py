"""Static figures for the reports, drawn only from artifacts/metrics/*.json.

Run with: python -m citypulse.figures (matplotlib is a development dependency)
"""

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from citypulse.paths import ARTIFACTS

BLUE, ORANGE, AQUA, INK, MUTED, GRID = "#257de0", "#f47230", "#00b894", "#191919", "#666666", "#e4e4e4"
plt.rcParams.update({
    "font.family": "sans-serif", "font.size": 10, "text.color": INK, "axes.labelcolor": MUTED,
    "xtick.color": MUTED, "ytick.color": MUTED, "axes.edgecolor": GRID, "axes.spines.top": False,
    "axes.spines.right": False, "axes.titlelocation": "left", "axes.titlesize": 11,
    "axes.titleweight": "bold", "savefig.dpi": 160, "savefig.bbox": "tight",
})  # fmt: skip


def load(name: str) -> dict:
    return json.loads((ARTIFACTS / "metrics" / f"{name}.json").read_text(encoding="utf-8"))


def percent(log_change: pd.Series) -> pd.Series:
    return 100 * (np.exp(log_change) - 1)


def save(fig: plt.Figure, name: str) -> None:
    path = ARTIFACTS / "figures" / f"{name}.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path)
    plt.close(fig)
    print(f"wrote {path}")


def kumbh() -> None:
    d = pd.DataFrame(load("exp3_kumbh")["rings"])
    fig, ax = plt.subplots(figsize=(7.5, 4))
    ax.axhline(0, color=MUTED, lw=0.8)
    ax.grid(axis="y", color=GRID, lw=0.6)
    names = [f"{int(a)}–{int(b)}" if b <= 600 else "over 600" for a, b in
             d.drop_duplicates("from_km")[["from_km", "to_km"]].itertuples(index=False)]  # fmt: skip
    for (month, g), label, color in zip(
        d.groupby("month"), ("January", "February", "March (after)"), (BLUE, ORANGE, AQUA), strict=True
    ):
        y = percent(g["mean"]).to_numpy()
        err = [y - percent(g["mean"] - 1.96 * g.se), percent(g["mean"] + 1.96 * g.se) - y]
        ax.errorbar(range(len(g)), y, err, color=color, lw=2, marker="o", ms=6, elinewidth=1, label=label)
    ax.set_xticks(range(len(names)), names)
    ax.set(xlabel="Distance from the Sangam, Prayagraj (km)", ylabel="Change in cars, %",
           title="Car traffic near Prayagraj soared in the Maha Kumbh, then fell back")  # fmt: skip
    ax.legend(frameon=False)
    save(fig, "kumbh_by_distance")


def england() -> None:
    d = pd.DataFrame(load("exp3_england")["pooled"]).query("weeks == 4").sort_values("estimate")
    fig, ax = plt.subplots(figsize=(7.5, 3.4))
    ax.axvline(0, color=MUTED, lw=0.8)
    ax.grid(axis="x", color=GRID, lw=0.6)
    x = percent(d.estimate)
    ax.errorbar(x, d.event_name, xerr=[x - percent(d.lo95), percent(d.hi95) - x], fmt="o", color=BLUE, ms=7, lw=2)
    ax.set(xlabel="Change in vehicles on event days, % (95% placebo interval)",
           title="Only the Grand Prix clearly changed counts")  # fmt: skip
    save(fig, "england_events")


def resolution() -> None:
    d = pd.DataFrame(load("exp4_resolution")["events"])
    gp = d[d.event_id.str.startswith("british") & d.resolution.isin(["day", "week", "month"])]
    fig, ax = plt.subplots(figsize=(7.5, 3.6))
    ax.axhline(0, color=MUTED, lw=0.8)
    ax.grid(axis="y", color=GRID, lw=0.6)
    for i, r in enumerate(["day", "week", "month"]):
        g = gp[gp.resolution == r]
        sd = g.placebo_sd.mean()
        ax.bar(i, 2 * 1.96 * sd * 100, bottom=-1.96 * sd * 100, width=0.5, color=GRID, zorder=0,
               label="Range expected by chance (95%)" if i == 0 else None)  # fmt: skip
        ax.scatter(np.full(len(g), i) + np.linspace(-0.12, 0.12, len(g)), 100 * g.estimate, color=BLUE, s=45,
                   label="Grand Prix, one dot a year" if i == 0 else None)  # fmt: skip
    ax.set_xticks(range(3), ["Daily counts", "Weekly totals", "Monthly totals"])
    ax.set(ylabel="Estimated effect (log points x 100)",
           title="The same event disappears when counts are added up over a month")  # fmt: skip
    ax.legend(frameon=False, loc="lower right")
    save(fig, "resolution")


if __name__ == "__main__":
    kumbh()
    england()
    resolution()
