"""Monte Carlo rank-stability analysis of the three MCDM methods.

Run from the repo root:  python3 montecarlo.py\n\nPerturbation scheme (deliberately the simplest defensible one):

    q'_i = q_i * (1 + e_i),  e_i ~ Uniform(-alpha, +alpha)  i.i.d. over criteria
    q'_i <- q'_i / sum_k q'_k

Multiplicative rather than additive, so a criterion is perturbed in proportion
to its own importance (a 20% noise level moves the 0.189 weight of energy
efficiency by up to 0.038 and the 0.024 weight of environmental impact by up to
0.005), which keeps every draw non-negative and keeps the relative ordering of
the weights mostly intact. Renormalizing restores sum(q) = 1. At alpha = 0 the
draw is the baseline weight vector exactly, which is asserted below.

The decision matrix and the Min/Max directions are held fixed; only the weights
carry the uncertainty, because the weights are the part of this model that came
from a 10-expert judgement panel.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

import pandas as pd

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))

from src import copras, topsis, waspas, weights as weights_mod
from src.ranking import excel_rank as excel_rank_series

ALTERNATIVES = [f"A{j}" for j in range(1, 12)]


def load_inputs():
    """Same loading convention as tests/validate.py."""
    here = Path(__file__).resolve().parent
    dm = pd.read_csv(here / "data" / "decision_matrix.csv").set_index("Criterion")
    return {
        "matrix": dm[ALTERNATIVES].astype(float),
        "flags": dm["MinMax"],
        "expert_ranks": pd.read_csv(here / "data" / "expert_ranks.csv").set_index("Expert"),
    }


def excel_rank(values):
    """Vectorized Excel competition ranking over the last axis, 1 = largest."""
    v = np.asarray(values, dtype=float)
    greater = (v[..., None, :] > v[..., :, None]).sum(axis=-1)
    return greater + 1


def scores_batch(X, W, is_max, lam=0.5):
    """Score every alternative under each weight vector in W (n_runs, n_criteria).

    Vectorized restatement of the formulas in src/, needed because looping
    src.*.run() 10,000 times per level is too slow. The zero-noise gate in
    main() asserts it agrees with the src modules exactly before any noise runs.
    """
    # COPRAS
    base = X / X.sum(axis=1, keepdims=True)
    d = W[:, :, None] * base[None, :, :]
    Sp = d[:, is_max, :].sum(axis=1)
    Sm = d[:, ~is_max, :].sum(axis=1)
    Sm_min = Sm.min(axis=1, keepdims=True)
    Sm_sum = Sm.sum(axis=1, keepdims=True)
    ratio_sum = (Sm_min / Sm).sum(axis=1, keepdims=True)
    copras_Q = Sp + (Sm_min * Sm_sum) / (Sm * ratio_sum)

    # TOPSIS (squared distances, as in the workbook)
    r = X / np.sqrt((X ** 2).sum(axis=1, keepdims=True))
    v = W[:, :, None] * r[None, :, :]
    vmax, vmin = v.max(axis=2), v.min(axis=2)
    v_best = np.where(is_max[None, :], vmax, vmin)[:, :, None]
    v_worst = np.where(is_max[None, :], vmin, vmax)[:, :, None]
    tp = ((v - v_best) ** 2).sum(axis=1)
    tm = ((v - v_worst) ** 2).sum(axis=1)
    topsis_C = tm / (tp + tm)

    # WASPAS
    nrm = np.where(is_max[:, None],
                   X / X.max(axis=1, keepdims=True),
                   X.min(axis=1, keepdims=True) / X)
    WSM = W @ nrm
    WPM = np.exp(W @ np.log(nrm))
    waspas_Q = lam * WSM + (1.0 - lam) * WPM

    return {"COPRAS": copras_Q, "TOPSIS": topsis_C, "WASPAS": waspas_Q}

HERE = Path(__file__).resolve().parent
N_RUNS = 10_000
SEED = 20260817
NOISE_LEVELS = [0.00, 0.05, 0.10, 0.15, 0.20, 0.30, 0.40, 0.50, 0.75, 1.00]
HEADLINE_ALPHA = 0.20
METHODS = ["COPRAS", "TOPSIS", "WASPAS"]

# Sequential blue ramp, light -> dark (steps 100..700), plus the chart surface
# for the "never happens" cell so empty cells recede instead of shouting.
SURFACE = "#fcfcfb"
BLUE_RAMP = ["#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5", "#256abf", "#184f95", "#0d366b"]
INK = "#0b0b0b"
INK_MUTED = "#898781"
CMAP = LinearSegmentedColormap.from_list("seq_blue", [SURFACE] + BLUE_RAMP)


def perturbed_weights(q: np.ndarray, alpha: float, n_runs: int,
                      rng: np.random.Generator) -> np.ndarray:
    """(n_runs, n_criteria) renormalized multiplicative-uniform weight draws."""
    if alpha == 0.0:
        return np.tile(q, (n_runs, 1))
    noise = rng.uniform(-alpha, alpha, size=(n_runs, q.size))
    W = q[None, :] * (1.0 + noise)
    return W / W.sum(axis=1, keepdims=True)


def run_level(X: np.ndarray, q: np.ndarray, is_max: np.ndarray, alpha: float,
              n_runs: int, rng: np.random.Generator) -> dict[str, np.ndarray]:
    """{method: (n_runs, 11) integer ranks} for one noise level."""
    W = perturbed_weights(q, alpha, n_runs, rng)
    return {m: excel_rank(s) for m, s in scores_batch(X, W, is_max).items()}


def rank_frequency(ranks: np.ndarray, n_alt: int = 11) -> np.ndarray:
    """(n_alt, n_alt) matrix: share of runs alternative j lands on rank r."""
    freq = np.zeros((n_alt, n_alt))
    for j in range(n_alt):
        counts = np.bincount(ranks[:, j], minlength=n_alt + 1)[1:n_alt + 1]
        freq[j] = counts / ranks.shape[0]
    return freq


# --------------------------------------------------------------------------


def main() -> None:
    inputs = load_inputs()
    q_series = weights_mod.run(inputs["expert_ranks"])["weights"]
    q = q_series.to_numpy(dtype=float)
    X = inputs["matrix"].to_numpy(dtype=float)
    is_max = (inputs["flags"] == "Max").to_numpy()

    single_results = {
        "COPRAS": copras.run(inputs["matrix"], q_series, inputs["flags"]),
        "TOPSIS": topsis.run(inputs["matrix"], q_series, inputs["flags"]),
        "WASPAS": waspas.run(inputs["matrix"], q_series, inputs["flags"]),
    }
    baseline = {
        "COPRAS": single_results["COPRAS"]["rank"].to_numpy(),
        "TOPSIS": single_results["TOPSIS"]["rank"].to_numpy(),
        "WASPAS": single_results["WASPAS"]["rank"].to_numpy(),
    }
    baseline_top4 = {m: set(np.argsort(r)[:4].tolist()) for m, r in baseline.items()}

    print("=" * 78)
    print("Monte Carlo rank stability")
    print(f"perturbation: q_i * (1 + U(-alpha, alpha)), renormalized; "
          f"N = {N_RUNS:,} per level; seed = {SEED}")
    print("=" * 78)

    rng = np.random.default_rng(SEED)

    # ---- Zero-noise sanity gate ------------------------------------------
    zero = run_level(X, q, is_max, 0.0, 64, rng)
    ok = all(np.array_equal(zero[m], np.tile(baseline[m], (64, 1))) for m in METHODS)
    print(f"\nZero-noise check: batch scorer reproduces the baseline ranks exactly "
          f"in every run -- {'PASS' if ok else 'FAIL'}")
    if not ok:
        for m in METHODS:
            if not np.array_equal(zero[m], np.tile(baseline[m], (64, 1))):
                print(f"  {m}: baseline {baseline[m]} vs batch run 0 {zero[m][0]}")
        raise SystemExit(1)

    # Batch scores must also equal the single-shot scores, not just the ranks.
    single = {"COPRAS": single_results["COPRAS"]["q"].to_numpy(),
              "TOPSIS": single_results["TOPSIS"]["closeness"].to_numpy(),
              "WASPAS": single_results["WASPAS"]["q"].to_numpy()}
    batch = scores_batch(X, np.tile(q, (1, 1)), is_max)
    for m in METHODS:
        dev = float(np.abs(batch[m][0] - single[m]).max())
        print(f"  {m}: max |batch - single-shot score| = {dev:.3e}")

    # ---- Noise sweep ------------------------------------------------------
    sweep: dict[float, dict[str, np.ndarray]] = {}
    print(f"\n{'alpha':>6} | " + " | ".join(f"{m:^30}" for m in METHODS))
    print(f"{'':>6} | " + " | ".join(f"{'P(A9=1st)':>10}{'P(top4 set)':>11}{'P(exact)':>9}"
                                     for _ in METHODS))
    print("-" * 106)
    summary_rows = []
    for alpha in NOISE_LEVELS:
        sweep[alpha] = run_level(X, q, is_max, alpha, N_RUNS, rng)
        cells, row = [], {"alpha": alpha}
        for m in METHODS:
            r = sweep[alpha][m]
            p_a9 = float((r[:, 8] == 1).mean())
            top4 = np.argsort(r, axis=1, kind="stable")[:, :4]
            p_top4 = float(np.mean([set(t.tolist()) == baseline_top4[m] for t in top4]))
            p_exact = float((r == baseline[m][None, :]).all(axis=1).mean())
            cells.append(f"{p_a9:>10.4f}{p_top4:>11.4f}{p_exact:>9.4f}")
            row[m] = {"p_a9_first": p_a9, "p_top4_set": p_top4, "p_exact_ranking": p_exact}
        summary_rows.append(row)
        print(f"{alpha:>6.2f} | " + " | ".join(cells))

    # ---- Headline level: per-alternative hold rates -----------------------
    head = sweep[HEADLINE_ALPHA]
    freqs = {m: rank_frequency(head[m]) for m in METHODS}
    hold = {m: np.array([freqs[m][j, baseline[m][j] - 1] for j in range(11)])
            for m in METHODS}

    print(f"\nPer-alternative hold rate of the baseline rank at alpha = {HEADLINE_ALPHA:.2f}")
    print(f"{'alt':<5}" + "".join(f"{m + ' rk':>12}{'hold':>8}{'modal':>7}" for m in METHODS))
    for j, a in enumerate(ALTERNATIVES):
        line = f"{a:<5}"
        for m in METHODS:
            modal = int(np.argmax(freqs[m][j])) + 1
            line += f"{baseline[m][j]:>12d}{hold[m][j]:>8.3f}{modal:>7d}"
        print(line)

    # ---- Where the flips happen -------------------------------------------
    print(f"\nMost frequent rank displacements at alpha = {HEADLINE_ALPHA:.2f} "
          f"(alternative, baseline rank -> observed rank, share of runs)")
    for m in METHODS:
        moves = []
        for j in range(11):
            for r in range(11):
                if r + 1 != baseline[m][j] and freqs[m][j, r] > 0.02:
                    moves.append((freqs[m][j, r], ALTERNATIVES[j], baseline[m][j], r + 1))
        moves.sort(reverse=True)
        top = ", ".join(f"{a} {b}->{o} {p:.1%}" for p, a, b, o in moves[:6]) or "none above 2%"
        print(f"  {m:<7} {top}")

    # ---- Who unseats A9, and where -----------------------------------------
    print("\nWhen A9 loses first place, who takes it (share of all runs at that level)")
    for alpha in NOISE_LEVELS:
        parts = []
        for m in METHODS:
            r = sweep[alpha][m]
            lost = r[:, 8] != 1
            if not lost.any():
                parts.append(f"{m}: never")
                continue
            winners = np.argmin(r[lost], axis=1)
            counts = np.bincount(winners, minlength=11) / r.shape[0]
            top = np.argsort(counts)[::-1][:2]
            parts.append(f"{m}: " + " ".join(f"{ALTERNATIVES[k]} {counts[k]:.2%}"
                                             for k in top if counts[k] > 0))
        print(f"  alpha {alpha:.2f}  " + " | ".join(parts))

    # ---- Chart ------------------------------------------------------------
    png = draw_chart(freqs, baseline, hold)
    print(f"\nchart written to {png}")

    (HERE / "montecarlo_results.json").write_text(json.dumps({
        "n_runs": N_RUNS, "seed": SEED, "headline_alpha": HEADLINE_ALPHA,
        "perturbation": "q_i * (1 + U(-alpha, alpha)), renormalized to sum 1",
        "baseline_ranks": {m: baseline[m].tolist() for m in METHODS},
        "sweep": summary_rows,
        "hold_rates_headline": {m: hold[m].tolist() for m in METHODS},
        "rank_frequency_headline": {m: freqs[m].tolist() for m in METHODS},
    }, indent=2), encoding="utf-8")


def draw_chart(freqs, baseline, hold) -> Path:
    fig, axes = plt.subplots(1, 3, figsize=(13.6, 5.4), sharey=True)
    fig.patch.set_facecolor(SURFACE)

    for ax, m in zip(axes, METHODS):
        ax.set_facecolor(SURFACE)
        mesh = ax.pcolormesh(np.arange(0.5, 12.5), np.arange(0.5, 12.5), freqs[m],
                             cmap=CMAP, vmin=0.0, vmax=1.0,
                             edgecolors=SURFACE, linewidth=1.6)
        for j in range(11):
            for r in range(11):
                p = freqs[m][j, r]
                if p >= 0.015:
                    ax.text(r + 1, j + 1, f"{p * 100:.0f}", ha="center", va="center",
                            fontsize=7.5,
                            color="#ffffff" if p > 0.55 else INK)
            # ring the baseline (Excel) rank
            ax.add_patch(plt.Rectangle((baseline[m][j] - 0.5, j + 0.5), 1, 1,
                                       fill=False, edgecolor=INK, linewidth=1.4,
                                       zorder=5))
        ax.set_xticks(range(1, 12))
        ax.set_yticks(range(1, 12))
        ax.set_xlabel("Rank obtained", fontsize=9, color=INK_MUTED)
        ax.set_title(m, fontsize=12, color=INK, pad=8)
        ax.invert_yaxis()
        ax.tick_params(length=0, labelsize=8.5, colors=INK_MUTED)
        for s in ax.spines.values():
            s.set_visible(False)

    axes[0].set_yticklabels(ALTERNATIVES, fontsize=9, color=INK)
    axes[0].set_ylabel("Alternative", fontsize=9, color=INK_MUTED)

    fig.subplots_adjust(top=0.78, bottom=0.10, left=0.055, right=0.915)
    cax = fig.add_axes([0.935, 0.10, 0.012, 0.68])
    cbar = fig.colorbar(mesh, cax=cax)
    cbar.set_label("Share of runs (%)", fontsize=9, color=INK_MUTED)
    cbar.set_ticks([0, 0.25, 0.5, 0.75, 1.0])
    cbar.set_ticklabels(["0", "25", "50", "75", "100"])
    cbar.ax.tick_params(length=0, labelsize=8.5, colors=INK_MUTED)
    cbar.outline.set_visible(False)

    fig.suptitle("Rank stability under expert-weight uncertainty", fontsize=15,
                 color=INK, x=0.055, ha="left", y=0.975)
    fig.text(0.055, 0.905,
             f"Monte Carlo, N = {N_RUNS:,} runs per method. Each criterion weight is "
             f"multiplied by 1 + U(-{HEADLINE_ALPHA:.0%}, +{HEADLINE_ALPHA:.0%}) and the "
             f"vector is renormalized to sum 1.\nCell value = share of runs, in percent "
             f"(blank below 1.5%). The outlined cell is the alternative's baseline rank "
             f"in the Excel workbook.",
             fontsize=9, color=INK_MUTED, ha="left", va="top")

    out = HERE / "rank_stability.png"
    fig.savefig(out, dpi=200, facecolor=SURFACE)
    plt.close(fig)
    return out


if __name__ == "__main__":
    main()
