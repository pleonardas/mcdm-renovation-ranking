#!/usr/bin/env python3
"""Rebuild monthly_heating.png from the monthly meter output of both runs.

The IDFs request NaturalGas:Facility and Electricity:Facility at Monthly
resolution, so a run made with `energyplus -r` leaves eplusmtr.csv in each
output folder. This script reads those two files and draws the grouped-bar
comparison chart used on the results sheet.

Usage: python3 make_monthly_chart.py <out_baseline_dir> <out_variant_dir>
Needs matplotlib; standard library otherwise.
"""

import csv
import pathlib
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def monthly_gas_kwh(out_dir):
    """Last 12 rows of eplusmtr.csv are the annual months; earlier rows are sizing days."""
    rows = list(csv.reader(open(pathlib.Path(out_dir) / "eplusmtr.csv")))[1:]
    return [float(r[1]) / 3.6e6 for r in rows[-12:]]


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    base = monthly_gas_kwh(sys.argv[1])
    vari = monthly_gas_kwh(sys.argv[2])

    fig, ax = plt.subplots(figsize=(13.6, 4.0), dpi=200)
    fig.patch.set_facecolor("#f7f7f7")
    ax.set_facecolor("#f7f7f7")
    x = np.arange(12)
    w = 0.38
    ax.bar(x - w / 2, base, w, color="#08519c", label="Baseline wall")
    ax.bar(x + w / 2, vari, w, color="#9ecae1", label="With insulation")
    ax.set_xticks(x)
    ax.set_xticklabels(MONTHS, fontsize=11, color="#444444")
    ax.set_ylabel("Heating, natural gas (kWh/month)", fontsize=11, color="#666666")
    ax.tick_params(colors="#666666", labelsize=10)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color("#bbbbbb")
    ax.yaxis.grid(True, color="#dddddd", linewidth=0.8)
    ax.set_axisbelow(True)
    ax.legend(frameon=False, fontsize=11, loc="upper center", ncol=2)
    fig.text(0.055, 0.955, "Monthly heating energy use, baseline vs insulated exterior wall",
             fontsize=16, color="#111111", va="top")
    fig.text(0.055, 0.865,
             "EnergyPlus 26.1, three-zone example house, Vilnius TMYx 2011-2025. "
             "One change: insulation added to the living-zone exterior wall.\n"
             f"Annual heating gas {sum(base):,.0f} kWh baseline, {sum(vari):,.0f} kWh insulated: "
             f"{sum(base) - sum(vari):,.0f} kWh less. Cooling electricity rises slightly in summer (not shown).",
             fontsize=9.5, color="#888888", va="top")
    plt.subplots_adjust(top=0.72, bottom=0.11, left=0.055, right=0.985)
    out = HERE / "monthly_heating.png"
    fig.savefig(out, facecolor=fig.get_facecolor())
    print("saved", out)


if __name__ == "__main__":
    main()
