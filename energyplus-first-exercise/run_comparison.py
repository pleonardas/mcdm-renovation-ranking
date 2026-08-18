#!/usr/bin/env python3
"""Run baseline.idf and variant.idf in EnergyPlus and report the annual energy saving.

Usage:
    python3 run_comparison.py                        # run both Vilnius simulations, then report
    python3 run_comparison.py --report               # reuse existing Vilnius results, just report
    python3 run_comparison.py --climate chicago      # same, on the bundled Chicago TMY3 file
    python3 run_comparison.py --climate chicago --report

Default climate is Vilnius, using the TMYx file kept in weather/ next to this script.
Chicago is kept as a documented option because it was the first run and it is the
climate the example model was originally sited in.

Standard library only. No virtual environment needed.
"""

import argparse
import csv
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
EPLUS = pathlib.Path.home() / "Applications" / "EnergyPlus-26.1.0" / "energyplus"

# Vilnius International Airport, WMO 267300, TMYx assembled from 2011-2025 records,
# downloaded from climate.onebuilding.org and kept in this project folder.
VILNIUS_EPW = HERE / "weather" / "LTU_VL_Vilnius.Intl.AP.267300_TMYx.2011-2025.epw"

# Chicago O'Hare TMY3, bundled with EnergyPlus. Not copied into this folder because
# it ships with the program.
CHICAGO_EPW = (
    pathlib.Path.home()
    / "Applications"
    / "EnergyPlus-26.1.0"
    / "WeatherData"
    / "USA_IL_Chicago-OHare.Intl.AP.725300_TMY3.epw"
)

# climate name -> (weather file, output directory suffix)
CLIMATES = {
    "vilnius": (VILNIUS_EPW, "_vilnius"),
    "chicago": (CHICAGO_EPW, ""),
}
DEFAULT_CLIMATE = "vilnius"

CASES = [("baseline", "baseline.idf"), ("variant", "variant.idf")]
GJ_TO_KWH = 1000.0 / 3.6  # 277.778 kWh per GJ


def outdir_for(case: str, climate: str) -> pathlib.Path:
    return HERE / f"out_{case}{CLIMATES[climate][1]}"


def run_case(name: str, idf: str, climate: str) -> pathlib.Path:
    weather = CLIMATES[climate][0]
    if not weather.exists():
        sys.exit(f"missing weather file: {weather}")
    outdir = outdir_for(name, climate)
    cmd = [str(EPLUS), "-w", str(weather), "-d", str(outdir), "-r", str(HERE / idf)]
    print(f"running {name} ({climate}): {' '.join(cmd)}")
    result = subprocess.run(cmd, cwd=HERE, capture_output=True, text=True)
    if result.returncode != 0:
        sys.exit(f"EnergyPlus failed for {name}:\n{result.stdout[-2000:]}\n{result.stderr[-2000:]}")
    return outdir


def read_table_csv(outdir: pathlib.Path) -> list[list[str]]:
    path = outdir / "eplustbl.csv"
    if not path.exists():
        sys.exit(f"missing {path}; run without --report first")
    # EnergyPlus writes this file as latin-1, not UTF-8; the degree sign in the
    # latitude and longitude rows is byte 0xb0 and raises UnicodeDecodeError otherwise.
    with open(path, encoding="latin-1", newline="") as handle:
        return list(csv.reader(handle))


def total_site_energy_gj(rows: list[list[str]]) -> float:
    for row in rows:
        if len(row) > 2 and row[1].strip() == "Total Site Energy":
            return float(row[2])
    sys.exit("Total Site Energy row not found")


def end_use_gj(rows: list[list[str]], use: str) -> float:
    """Sum every fuel column of one row of the End Uses table (GJ)."""
    for i, row in enumerate(rows):
        if row and row[0].strip() == "End Uses":
            header = rows[i + 2]
            break
    else:
        sys.exit("End Uses table not found")
    fuel_cols = [j for j, h in enumerate(header) if h.strip().endswith("[GJ]")]
    for row in rows[i + 3:]:
        if len(row) > 2 and row[1].strip() == use:
            return sum(float(row[j] or 0) for j in fuel_cols)
    sys.exit(f"End use {use!r} not found")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", action="store_true", help="skip the simulations, reuse results")
    parser.add_argument(
        "--climate",
        choices=sorted(CLIMATES),
        default=DEFAULT_CLIMATE,
        help=f"weather file to use (default: {DEFAULT_CLIMATE})",
    )
    args = parser.parse_args()

    results = {}
    for name, idf in CASES:
        outdir = outdir_for(name, args.climate) if args.report else run_case(name, idf, args.climate)
        rows = read_table_csv(outdir)
        results[name] = {
            "Heating (natural gas)": end_use_gj(rows, "Heating"),
            "Cooling (electricity)": end_use_gj(rows, "Cooling"),
            "Fans (electricity)": end_use_gj(rows, "Fans"),
            "Total site energy": total_site_energy_gj(rows),
        }

    table = [["Quantity", "Baseline [kWh]", "Variant [kWh]", "Saving [kWh]", "Saving [%]"]]
    for label in results["baseline"]:
        base = results["baseline"][label] * GJ_TO_KWH
        var = results["variant"][label] * GJ_TO_KWH
        pct = (base - var) / base * 100 if base else 0.0
        table.append([label, f"{base:.0f}", f"{var:.0f}", f"{base - var:.0f}", f"{pct:.1f}"])

    widths = [max(len(r[c]) for r in table) for c in range(5)]
    print(f"\nclimate: {args.climate} ({CLIMATES[args.climate][0].name})")
    for k, row in enumerate(table):
        print("  ".join(cell.ljust(widths[c]) for c, cell in enumerate(row)).rstrip())
        if k == 0:
            print("  ".join("-" * w for w in widths))

    out = HERE / f"comparison_{args.climate}.csv"
    with open(out, "w", newline="") as handle:
        csv.writer(handle).writerows(table)
    print(f"\nwritten: {out}")


if __name__ == "__main__":
    main()
