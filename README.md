# MCDM renovation ranking

Python implementation of the COPRAS, TOPSIS and WASPAS calculations behind the renovation alternative ranking from my 2023 master's thesis ("Analysis of the Application of Modern Technologies in the Modernization of Buildings", Vilnius Gediminas Technical University), validated stage by stage against the original spreadsheet, plus one question the spreadsheet could not answer: how much of the ranking survives uncertainty in the expert weights.

![Rank stability under expert-weight uncertainty](rank_stability.png)

## Case study

Eleven renovation alternatives (A1 to A11) for a residential building are scored on nine criteria: time, energy efficiency, functionality, durability, comfort, aesthetics, environmental impact, return on investment and maintenance. Ten experts ranked the nine criteria by importance; criterion weights are rank-sum proportional (the weight of criterion i is its rank sum divided by 450, the total of all ranks handed out), and the experts agree strongly, with Kendall's W = 0.889. The criterion names in the data files are romanized Lithuanian, with English translations alongside.

## Methods

**COPRAS** sum-normalizes the decision matrix, weights it, and splits each alternative's weighted scores into a benefit sum S+ and a cost sum S-. The two directions are aggregated proportionally into a relative significance Q, and the utility degree Nj = Q / Qmax gives the final ordering.

**TOPSIS** vector-normalizes the matrix, weights it, and assembles an ideal best and ideal worst point criterion by criterion. Each alternative is scored by its closeness to the ideal best relative to its distance from the ideal worst. Spreadsheet note: the original workbook computes the separation measures as squared Euclidean distances, without the square root that textbook TOPSIS takes. This implementation reproduces the squared form so the validation is cell for cell, and reports the textbook variant alongside (`closeness_textbook`); on this data both give the same ranking, but the closeness coefficients differ.

**WASPAS** linearly normalizes the matrix (benefit criteria against the column maximum, cost criteria as minimum over value), then blends an additive aggregation (WSM) and a multiplicative one (WPM) with a mixing parameter lambda. The workbook fixes lambda at 0.5; `src/waspas.py` exposes it as a parameter.

**Weights** come from the expert panel by plain rank-sum proportion, reproduced in `src/weights.py` together with the consensus ranking and the agreement statistics.

**Monte Carlo.** `montecarlo.py` perturbs each criterion weight multiplicatively, q_i * (1 + U(-alpha, +alpha)), renormalizes, and re-scores all three methods 10,000 times per noise level (fixed seed 20260817). A vectorized scorer is used for speed and is gated by a zero-noise check that it reproduces the `src/` modules exactly before any noise runs.

## Data

- `data/decision_matrix.csv`: the 9 x 11 decision matrix, with the Min/Max direction and weight of each criterion.
- `data/expert_ranks.csv`: the ten experts' rankings of the nine criteria (9 = most important; every expert's ranks sum to 45).
- `data/weights.csv`: the derived rank-sum weights.
- `tests/expected/`: the spreadsheet's own cached values for every intermediate stage and every final output, the validation targets. `manifest.json` records the source and comparison mode of each.

## How to run

```
python3 -m venv .venv && ./.venv/bin/pip install -r requirements.txt
./.venv/bin/python tests/validate.py all     # full validation, 41/41 checks
./.venv/bin/python tests/validate.py copras  # or topsis, waspas, weights
./.venv/bin/python montecarlo.py             # noise sweep + rank_stability.png
```

## Results

All three methods agree on the top of the ranking: A9 first, then A1, A2 and A11. The full validation reproduces the original spreadsheet at 41 of 41 checkpoints, covering every intermediate matrix, the expert-weighting chain, the final scores at full cached precision, and a cross-check of the WASPAS additive component against the workbook's SAW block. The largest deviation anywhere is at the level of the values' printed rounding.

Under weight uncertainty, the podium is stable: A9 keeps first place in 100 percent of 10,000 runs up to 50 percent multiplicative noise under COPRAS and WASPAS, and in 98.7 percent of runs at 20 percent noise under TOPSIS. The top-four set {A9, A1, A2, A11} survives 20 percent noise in essentially all runs. What does move is the middle of the table, where near-ties flip (the WASPAS scores of A3 and A5 differ by 7e-05, so their order is not meaningful). The exact full ranking, by contrast, decays quickly with noise, which is why podium stability rather than exact-ranking probability is the right thing to report.

## Energy simulation: a first exercise

`energyplus-first-exercise/` holds a deliberately small first EnergyPlus exercise, separate from the ranking work: the example house bundled with EnergyPlus 26.1, run under Vilnius weather with one insulation change, with the annual result, its documented limits, and a rerunnable comparison script. See `energyplus-first-exercise/exercise_summary.md`.

## Provenance

The method choices, the expert data and the case study are from my master's thesis, where the original analysis was carried out in a spreadsheet (2023). The Python implementation is from 2026, developed with AI assistance, and validated stage by stage against the original workbook's cached values; `tests/validate.py` is the record of that comparison.
