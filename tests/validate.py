#!/usr/bin/env python3
"""Stage-by-stage validation of the Python rebuild against the Excel's own values.

Usage:
    python3 tests/validate.py weights
    python3 tests/validate.py copras | topsis | waspas
    python3 tests/validate.py all

It imports src/<method>.py, calls run(), and compares every stage the module
returns against tests/expected/. Stages that are not returned yet are reported as
missing and skipped, and a module that still raises NotImplementedError is skipped
cleanly, so the harness is useful from the first stage onwards.

Tolerance. The default is 1e-9. Where the expected value was copied from
formula_map.md at a rounded precision, the comparison is loosened to half a unit
in the last printed decimal, which is the real bound the document gives, and
tightened again to at most 1e-6 relative (values printed with very few decimals in
that document, such as 1 or 0.75, are exact decimals rather than rounded ones, so
their nominal half-unit bound would be uselessly wide).
tests/expected/manifest.json records the source and the compare mode of every
stage.
"""

import importlib
import json
import pathlib
import sys
import traceback

import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parent.parent
EXPECTED = ROOT / "tests" / "expected"
sys.path.insert(0, str(ROOT))

DEFAULT_TOL = 1e-9
PRINTED_TOL_CAP = 1e-6
MAX_SHOWN = 5


# --- loading -----------------------------------------------------------------

def load_inputs():
    dm = pd.read_csv(ROOT / "data" / "decision_matrix.csv")
    alts = [c for c in dm.columns if c.startswith("A") and c[1:].isdigit()]
    dm = dm.set_index("Criterion")
    return {
        "matrix": dm[alts].astype(float),
        "weights": dm["Weight_qj"].astype(float),
        "flags": dm["MinMax"],
        "expert_ranks": pd.read_csv(ROOT / "data" / "expert_ranks.csv").set_index("Expert"),
    }


def load_expected(spec):
    """Return (values DataFrame as float, decimals DataFrame as int)."""
    raw = pd.read_csv(EXPECTED / spec["file"], index_col=0, dtype=str)
    if spec["kind"] == "vector":
        raw = raw[["Value"]]
    values = raw.astype(float)
    decimals = raw.map(lambda s: len(s.split(".")[1]) if "." in s else 0)
    return values, decimals


def tolerance(expected, dec, spec):
    if spec["compare"] == "exact":
        return 0.0
    if spec["compare"] == "rtol":
        return max(DEFAULT_TOL, spec["rtol"] * abs(expected))
    cap = PRINTED_TOL_CAP * max(1.0, abs(expected))
    return max(DEFAULT_TOL, min(0.5 * 10.0 ** -dec, cap))


# --- shaping the student's output --------------------------------------------

def as_frame(got, expected, spec):
    """Coerce whatever run() returned into a DataFrame aligned with expected.

    Raises ValueError with a readable message when it cannot be aligned.
    """
    if isinstance(got, pd.DataFrame):
        frame = got
    elif isinstance(got, pd.Series):
        frame = got.to_frame("Value")
    elif isinstance(got, dict):
        frame = pd.Series(got).to_frame("Value")
    else:
        try:
            frame = pd.DataFrame(got)
        except Exception as exc:
            raise ValueError(f"cannot read a {type(got).__name__} as a table ({exc})")
        if spec["kind"] == "vector" and frame.shape[1] == 1:
            frame.columns = ["Value"]

    if spec["kind"] == "vector" and frame.shape[1] == 1:
        frame.columns = ["Value"]

    if frame.shape != expected.shape:
        raise ValueError(f"shape is {frame.shape}, expected {expected.shape}")

    # Align by label when the labels match, otherwise fall back to position.
    if set(frame.index) == set(expected.index) and set(frame.columns) == set(expected.columns):
        frame = frame.loc[expected.index, expected.columns]
    else:
        frame = pd.DataFrame(frame.to_numpy(), index=expected.index, columns=expected.columns)
    return frame.astype(float)


# --- comparing ----------------------------------------------------------------

def compare(got, spec):
    expected, decimals = load_expected(spec)
    frame = as_frame(got, expected, spec)

    bad = []
    for row in expected.index:
        for col in expected.columns:
            e = float(expected.at[row, col])
            g = float(frame.at[row, col])
            tol = tolerance(e, decimals.at[row, col], spec)
            if not abs(e - g) <= tol:
                cell = row if spec["kind"] == "vector" else f"{row} / {col}"
                bad.append((cell, e, g, abs(e - g), tol))
    return bad, expected.size


TALLY = {"pass": 0, "fail": 0, "miss": 0}


def tally(ok, weight=1):
    TALLY["pass" if ok else "fail"] += weight
    return ok


def report_stage(name, got, spec):
    """Return True when the stage passed or was skipped, False when it failed."""
    label = f"  {name:<20}"
    weight = 3 if name == "q_components" else 1
    if got is None:
        print(f"{label} MISS  not returned by run() yet")
        TALLY["miss"] += weight
        return True
    try:
        bad, total = compare(got, spec)
    except Exception as exc:
        print(f"{label} ERROR {exc}")
        return tally(False, weight)
    if not bad:
        print(f"{label} PASS  {total} values")
        return tally(True, weight)
    tally(False, weight)
    print(f"{label} FAIL  {len(bad)} of {total} values off")
    for cell, e, g, diff, tol in bad[:MAX_SHOWN]:
        print(f"      {cell:<28} expected {e:<16.12g} got {g:<16.12g} diff {diff:.3e} > tol {tol:.1e}")
    if len(bad) > MAX_SHOWN:
        print(f"      ... and {len(bad) - MAX_SHOWN} more")
    return False


# --- checks beyond the per-stage tables ---------------------------------------

def check_scalar(label, got, expected, spec_compare):
    """One derived scalar against its manifest value."""
    if spec_compare == "exact":
        ok = got == expected
    elif spec_compare == "printed":
        s = str(expected)
        dec = len(s.split(".")[1]) if "." in s else 0
        ok = abs(got - expected) <= 0.5 * 10.0 ** -dec
    else:
        ok = abs(got - expected) <= DEFAULT_TOL
    print(f"  {label:<34} {'PASS' if ok else f'FAIL  got {got!r}, expected {expected!r}'}")
    return tally(ok)


def run_extra_checks(manifest, inputs, results):
    """Stage-0 scalars, the input matrix, the final targets, the SAW cross-check."""
    extras = manifest["extra_checks"]
    ok = True

    print("\nSTAGE 0 SCALARS  (derived from src.weights.run output)")
    w = results.get("weights") or {}
    if "rank_sums" in w and "weights" in w:
        S = w["rank_sums"].astype(float)
        n = len(S)
        n_experts = len(inputs["expert_ranks"])
        sc = extras["weights_scalars"]
        ok &= check_scalar("mean rank sum (Experts!N13)", float(S.mean()),
                           sc["mean_rank_sum"]["value"], sc["mean_rank_sum"]["compare"])
        sumsq = float(((S - S.mean()) ** 2).sum())
        ok &= check_scalar("SUMSQ deviations (Experts!Q13)", sumsq,
                           sc["sumsq_deviations"]["value"], sc["sumsq_deviations"]["compare"])
        kendall = sumsq * 12 / (n_experts ** 2 * (n ** 3 - n))
        ok &= check_scalar("Kendall W (Experts!Q14)", kendall,
                           sc["kendall_w"]["value"], sc["kendall_w"]["compare"])
        ok &= check_scalar("weight sum", float(w["weights"].sum()),
                           sc["weight_sum"]["value"], sc["weight_sum"]["compare"])
    else:
        print("  SKIP  weights stages not available")
        TALLY["miss"] += 4

    print("\nINPUT  (decision matrix vs the transcription in tests/expected)")
    spec = dict(extras["input"])
    ok &= report_stage("decision_matrix", inputs["matrix"], spec)

    print("\nFINAL TARGETS  (full cached precision, formula_map.md)")
    for f in extras["finals"]:
        spec = {"file": f["file"], "kind": "vector", "compare": "printed"}
        got = (results.get(f["method"]) or {}).get(f["key"])
        ok &= report_stage(f["label"], got, spec)

    print("\nCROSS-CHECKS")
    for c in extras["cross_checks"]:
        spec = {"file": c["file"], "kind": "vector", "compare": "exact"}
        wsm = (results.get("waspas") or {}).get("wsm")
        if wsm is None:
            print(f"  {c['label']:<34} MISS")
            TALLY["miss"] += 1
            continue
        from src.ranking import excel_rank
        ok &= report_stage(c["label"], excel_rank(wsm), spec)
    return ok


# --- driving ------------------------------------------------------------------

def run_method(method, spec, inputs):
    print(f"\n{method.upper()}  ({spec['module']}.{spec['call']})")
    try:
        module = importlib.import_module(spec["module"])
    except Exception:
        print(f"  cannot import {spec['module']}:")
        print("    " + traceback.format_exc().strip().splitlines()[-1])
        return False, None

    args = ((inputs["expert_ranks"],) if method == "weights"
            else (inputs["matrix"], inputs["weights"], inputs["flags"]))
    try:
        result = module.run(*args)
    except NotImplementedError as exc:
        print(f"  SKIP  run() is still a stub ({exc})")
        return True, None
    except Exception:
        print("  ERROR run() raised:")
        for line in traceback.format_exc().strip().splitlines()[-3:]:
            print("    " + line)
        return False, None

    if not isinstance(result, dict):
        print(f"  ERROR run() returned {type(result).__name__}, expected a dict of stage name -> result")
        return False, None

    ok = True
    for stage in spec["stages"]:
        ok &= report_stage(stage["stage"], result.get(stage["stage"]), stage)
    unknown = [k for k in result if k not in {s["stage"] for s in spec["stages"]}]
    if unknown:
        print(f"  note: extra keys not validated here: {', '.join(sorted(unknown))}")
    return ok, result


def main(argv):
    manifest = json.loads((EXPECTED / "manifest.json").read_text())
    methods = manifest["methods"]
    choices = list(methods) + ["all"]

    target = argv[1] if len(argv) > 1 else "all"
    if target not in choices:
        print(f"usage: python3 tests/validate.py [{' | '.join(choices)}]")
        return 2

    selected = list(methods) if target == "all" else [target]
    inputs = load_inputs()
    print(f"expected values: {EXPECTED}")
    print(f"tolerance: {DEFAULT_TOL:.0e} by default, "
          f"loosened to the printed precision where formula_map.md rounds (capped at {PRINTED_TOL_CAP:.0e})")

    ok = True
    results = {}
    for method in selected:
        method_ok, result = run_method(method, methods[method], inputs)
        ok &= method_ok
        results[method] = result

    if target == "all" and "extra_checks" in manifest:
        ok &= run_extra_checks(manifest, inputs, results)
        total = TALLY["pass"] + TALLY["fail"] + TALLY["miss"]
        line = f"{TALLY['pass']}/{total} checks PASS"
        if TALLY["fail"]:
            line += f", {TALLY['fail']} FAIL"
        if TALLY["miss"]:
            line += f", {TALLY['miss']} not returned yet"
        print("\n" + line)
    else:
        print("\n" + ("all checked stages passed" if ok else "there are failing stages, see above"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
